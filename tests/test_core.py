import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage
from rag.citations import cited_sources, validate_citations
from rag.model import json_list
from store.vector_store import Store
from rag.collect import collect_documents,cache_path,save_cache
from rag.graph import build_graph
from prep.wiki_client import retry_seconds,request_json
import config

# 테스트 전용 결정적 벡터. 실제 앱과 제출 데이터 색인에는 사용하지 않는다.
class TestEmbeddings(Embeddings):
    def embed_documents(self,texts):
        return [self.embed_query(t) for t in texts]
    def embed_query(self,text):
        raw = hashlib.sha256(text.encode()).digest()
        return [(x+1)/256 for x in raw]

GAME = {'id':'Q100','title':'테스트 게임','wiki_title':'테스트 게임','year':'2020',
        'series':['테스트 시리즈'],'genres':['모험'],'platforms':['PC']}
PAGE = {'page_id':42,'title':'테스트 게임','url':'https://ko.wikipedia.org/wiki/Test',
        'text':'테스트 게임은 2020년에 출시됐다. ' * 160}

class FakeModel:
    def __init__(self,replies):
        self.replies = iter(replies)
    def invoke(self,prompt):
        return AIMessage(content=next(self.replies))

class CoreTests(unittest.TestCase):
    def test_citation_group_and_bounds(self):
        sources = [{'title':str(i)} for i in range(3)]
        self.assertEqual([n for n,_ in cited_sources('사실 [근거 1, 3] [근거 1]',sources)],[1,3])
        self.assertEqual(cited_sources('안녕하세요',sources),[])
        self.assertIn('검증하지 못했습니다',validate_citations('사실 [근거 4]',sources))

    def test_json_retry_and_fallback(self):
        self.assertEqual(json_list(FakeModel(['oops','["ok"]']),'',lambda a:all(isinstance(x,str) for x in a),[]),['ok'])
        self.assertEqual(json_list(FakeModel(['{}','no']),'',lambda a:True,['fallback']),['fallback'])

    def test_retry_after(self):
        self.assertEqual(retry_seconds('30',2),30)
        self.assertEqual(retry_seconds('bad',2),2)

    def test_429_wait_and_recovery(self):
        limited = Mock(status_code=429,headers={'Retry-After':'7'})
        success = Mock(status_code=200)
        success.json.return_value = {'ok':True}
        with patch('prep.wiki_client.requests.get',side_effect=[limited,success]) as get,patch('prep.wiki_client.time.sleep') as sleep:
            self.assertEqual(request_json('https://example.com',{}),{'ok':True})
            self.assertEqual(get.call_count,2)
            self.assertTrue(any(c.args==(7.0,) for c in sleep.call_args_list))

    def test_cache_separates_games(self):
        self.assertNotEqual(cache_path('Q1','시리즈'),cache_path('Q2','시리즈'))

    def test_own_document_survives_search_failure(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = Store(TestEmbeddings(),Path(tmp)/'db')
            store.index_games([GAME])
            with patch.object(config,'WIKI_CACHE',Path(tmp)/'cache'),patch('rag.collect.wiki_client.fetch_page',return_value=PAGE),patch('rag.collect.wiki_client.search',side_effect=RuntimeError('network')):
                result = collect_documents(GAME,'출시일',FakeModel(['[]','[]']),store)
                self.assertIn(GAME['title'],result['titles'])

    def test_upsert_filter_and_rechunk(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = Store(TestEmbeddings(),Path(tmp)/'db')
            other = {**GAME,'id':'Q200','title':'다른 게임'}
            store.index_games([GAME,other])
            store.index_games([GAME,other])
            self.assertEqual(store.counts()['meta'],2)
            store.index_page(GAME,PAGE,'테스트')
            store.index_page(other,PAGE,'테스트')
            before = store.counts()['wiki']
            with patch.object(config,'CHUNK_SIZE',500),patch.object(config,'CHUNK_OVERLAP',100):
                store.index_page(GAME,PAGE,'테스트')
            self.assertGreater(store.counts()['wiki'],before)
            store.index_page(GAME,{**PAGE,'text':'짧은 새 문서'},'테스트')
            own = store.wiki.get(where={'game_id':GAME['id']})
            self.assertEqual(len(own['ids']),1)
            for kind in ('similarity','mmr'):
                sources = store.retrieve(GAME,'출시',search_type=kind)
                self.assertEqual(sources[0]['id'],GAME['id'])
                self.assertTrue(all(s['game_id']==GAME['id'] for s in sources))

    def test_own_document_cache_and_graph(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            store = Store(TestEmbeddings(),Path(tmp)/'db')
            store.index_games([GAME])
            cache = Path(tmp)/'cache'
            with patch.object(config,'WIKI_CACHE',cache),patch('rag.collect.wiki_client.fetch_page',return_value=PAGE) as fetch,patch('rag.collect.wiki_client.search',return_value=[]):
                first = collect_documents(GAME,'출시',FakeModel(['[]','[]']),store)
                self.assertIn(GAME['title'],first['titles'])
                second = collect_documents(GAME,'출시',FakeModel(['[]']),store)
                self.assertEqual(fetch.call_count,1)
                self.assertTrue(second['audit'][0]['cached'])
                graph = build_graph(store,FakeModel(['[]','2020년에 출시되었습니다. [근거 1]']))
                result = graph.invoke({'game':GAME,'question':'출시일?','history':[]})
                self.assertIn('[근거 1]',result['answer'])
                self.assertIn('retrieve',graph.get_graph().nodes)
                self.assertIn('generate',graph.get_graph().nodes)

if __name__=='__main__':
    unittest.main()
