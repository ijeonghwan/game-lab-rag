from datetime import datetime, timezone
import hashlib
import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
import config
from prep.game_text import game_text, metadata

class Store:
    def __init__(self, embeddings, path=None):
        self.client = chromadb.PersistentClient(path=str(path or config.DB_PATH),settings=Settings(anonymized_telemetry=False))
        self.meta = Chroma(client=self.client, collection_name='game_meta', embedding_function=embeddings)
        self.wiki = Chroma(client=self.client, collection_name='game_wiki', embedding_function=embeddings)

    def counts(self):
        return {n: self.client.get_collection('game_' + n).count() for n in ('meta','wiki')}

    def index_games(self, games):
        docs = [Document(page_content=game_text(g), metadata=metadata(g)) for g in games]
        for start in range(0, len(games), 32):
            self.meta.add_documents(docs[start:start+32], ids=[g['id'] for g in games[start:start+32]])
        return self.counts()['meta']

    def index_page(self, game, page, query):
        splitter = RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP, separators=['\n\n', '\n', '. ', ' ', ''])
        chunks = splitter.split_text(page['text'])
        if not chunks:
            return 0
        prefix = f"{game['id']}:{page['page_id']}:"
        old = self.wiki.get(where={'game_id': game['id']})
        old_ids = [i for i in old['ids'] if i.startswith(prefix)]
        ids = [prefix + str(i) for i in range(len(chunks))]
        docs = [Document(page_content=t, metadata={'doc_title': page['title'], 'title': page['title'],
            'url': page['url'], 'page_id': str(page['page_id']), 'game_id': game['id'],
            'game_title': game['title'], 'query': query, 'chunk_index': i,
            'collected_at': page.get('collected_at', datetime.now(timezone.utc).isoformat()),
            'source_type': page.get('source_type','위키백과'),
            'file_name': page.get('file_name',''), 'page_number': page.get('page_number',0),
            'license':page.get('license','')}) for i,t in enumerate(chunks)]
        # 업서트 성공 후 남은 꼬리 청크만 제거하여 청크 설정 변경 시 유령 청크를 방지한다.
        for start in range(0, len(docs), 32):
            self.wiki.add_documents(docs[start:start+32], ids=ids[start:start+32])
        stale = sorted(set(old_ids) - set(ids))
        if stale:
            self.wiki.delete(ids=stale)
        return len(chunks)

    def metadata_source(self, game):
        result = self.meta.get(ids=[game['id']])
        if not result['ids']:
            raise ValueError('선택한 게임의 메타데이터 색인이 없습니다.')
        return {'id': game['id'], 'text': result['documents'][0], **result['metadatas'][0]}

    def retrieve(self, game, question, search_type=None, k=None):
        sources = [self.metadata_source(game)]
        kind = search_type or config.SEARCH_TYPE
        if kind not in ('similarity','mmr') or (k is not None and (type(k) is not int or not 1<=k<=20)):
            raise ValueError('검색 방식 또는 Top-k 설정을 확인하세요.')
        scoped_question = f"{game['title']} {question}"
        args = {'k': k or config.TOP_K_WIKI, 'filter': {'game_id': game['id']}}
        if kind == 'mmr':
            docs = self.wiki.max_marginal_relevance_search(scoped_question, fetch_k=config.MMR_FETCH_K,
                       lambda_mult=config.MMR_LAMBDA, **args)
        else:
            docs = self.wiki.similarity_search(scoped_question, **args)
        sources += [{'id': f"{d.metadata['game_id']}:{d.metadata['page_id']}:{d.metadata['chunk_index']}",
                     'text': d.page_content, **d.metadata} for d in docs]
        return deduplicate(sources)

    def document_inventory(self,game_id):
        result = self.wiki.get(where={'game_id':game_id})
        inventory = {}
        for meta in result['metadatas']:
            key = (meta.get('source_type','위키백과'),meta.get('file_name') or meta['title'])
            row = inventory.setdefault(key,{'출처':key[0],'문서':key[1],'청크':0,'원문':meta.get('url','')})
            row['청크'] += 1
        return list(inventory.values())

def deduplicate(sources):
    seen_ids, seen_text, result = set(), set(), []
    for source in sources:
        key = hashlib.sha256(source['text'][:100].encode()).hexdigest()
        if source['id'] not in seen_ids and key not in seen_text:
            result.append(source)
            seen_ids.add(source['id'])
            seen_text.add(key)
    return result
