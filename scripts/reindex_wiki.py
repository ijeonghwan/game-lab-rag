"""원문 JSON 캐시에서 API 재호출 없이 위키 청크를 재구성한다."""
import json
from config import WIKI_CACHE, CHUNK_SIZE, CHUNK_OVERLAP
from prep.game_text import load_games
from rag.model import get_embeddings
from rag.collect import save_cache
from store.vector_store import Store

def main():
    lookup = {g['id']:g for g in load_games()}
    store = Store(get_embeddings())
    from config import DATA
    paths = list(WIKI_CACHE.glob('*.json'))+list((DATA/'pdf_cache').glob('*/*.json'))
    for path in paths:
        cached = json.loads(path.read_text(encoding='utf-8'))
        if cached['game_id'] not in lookup:
            continue
        for page in cached['pages']:
            store.index_page(lookup[cached['game_id']],page,cached.get('query','사용자 추가 PDF'))
        cached['chunk_signature'] = f'{CHUNK_SIZE}:{CHUNK_OVERLAP}'
        save_cache(path,cached)
    print(store.counts())

if __name__=='__main__':
    main()
