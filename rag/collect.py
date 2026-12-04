"""성공한 검색어만 캐시. 본문은 원본 JSON으로 보존하여 오프라인 재색인 가능."""
import hashlib
import json
import logging
import threading
from pathlib import Path
from datetime import datetime, timezone
import config
from prep import wiki_client
from rag.model import json_list
from rag.prompts import QUERY, SELECT

_lock = threading.RLock()
log = logging.getLogger(__name__)

def cache_path(game_id, query, root=None):
    name = hashlib.sha256((game_id + '\0' + query).encode()).hexdigest()
    return Path(root or config.WIKI_CACHE) / f'{name}.json'

def read_cache(path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None

def save_cache(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)

def collect_documents(game, question, model, store, history=None, progress=lambda _: None):
    progress('검색어 추출')
    extracted = json_list(model, QUERY + json.dumps({'game':game, 'question':question,
        'history':(history or [])[-config.HISTORY_TURNS*2:]}, ensure_ascii=False),
        lambda a: all(isinstance(x,str) and 0 < len(x) < 150 for x in a), [])
    queries = list(dict.fromkeys([game['wiki_title']] + extracted))[:config.MAX_QUERIES]
    titles, audit = [], []
    page_pool, indexed = {},set()
    with _lock:
        for query in queries:
            path = cache_path(game['id'], query)
            cached = read_cache(path)
            if not cached:
                cached = read_cache(cache_path(game['id'],query,config.DATA/'wiki_seed'))
            if cached:
                progress('수집 캐시 사용 · ' + query)
                for page in cached['pages']:
                    page_pool[page['title']] = page
                    # 원문 재호출 없이 현재 청크 설정에 맞게 재색인할 수 있다.
                    signature = f'{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}'
                    current = store.wiki.get(where={'$and':[{'game_id':game['id']}, {'page_id':str(page['page_id'])}]})
                    if not current['ids'] or cached.get('chunk_signature') != signature:
                        store.index_page(game, page, query)
                    titles.append(page['title'])
                    indexed.add(str(page['page_id']))
                if cached.get('chunk_signature') != f'{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}':
                    cached['chunk_signature'] = f'{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}'
                    save_cache(path,cached)
                audit.append({'query':query,'cached':True})
                continue
            progress('위키백과 검색 · ' + query)
            try:
                own = wiki_client.fetch_page(game['wiki_title']) if query == game['wiki_title'] else None
                # 검색 API가 실패해도 이미 확보한 자체 문서는 버리지 않는다.
                try:
                    candidates = wiki_client.search(query, config.MAX_CANDIDATES)
                except Exception:
                    if not own:
                        raise
                    candidates = []
                candidates = list({p['title']:p for p in candidates if '(동음이의)' not in p['title']}.values())
                progress('문서 선별')
                numbered = [{'number':i, **p} for i,p in enumerate(candidates,1)]
                chosen = json_list(model, SELECT + json.dumps({'game':game['title'], 'question':question,
                    'candidates':numbered}, ensure_ascii=False),
                    lambda a: all(type(x) is int and 1 <= x <= len(candidates) for x in a),
                    list(range(1, min(2,len(candidates))+1)))
                progress('수집·색인')
                pages = [own] if own else []
                for i in dict.fromkeys(chosen):
                    candidate = candidates[i-1]
                    if own and candidate['page_id'] == own['page_id']:
                        continue
                    try:
                        page = page_pool.get(candidate['title']) or wiki_client.fetch_page(candidate['title'])
                    except Exception as exc:
                        log.warning('related_page_failed game=%s error_type=%s',game['id'],type(exc).__name__)
                        continue
                    if page and not page.get('disambiguation'):
                        pages.append(page)
                pages = list({p['page_id']:p for p in pages}.values())
                for page in pages:
                    page['collected_at'] = datetime.now(timezone.utc).isoformat()
                    page_pool[page['title']] = page
                    if str(page['page_id']) not in indexed:
                        store.index_page(game,page,query)
                        indexed.add(str(page['page_id']))
                    titles.append(page['title'])
                record = {'query':query, 'cached':False, 'candidates':numbered,
                          'selected':[p['title'] for p in pages],
                          'discarded':[p['title'] for p in candidates if p['title'] not in {x['title'] for x in pages}]}
                audit.append(record)
                # 0건/자체 문서 실패는 성공 캐시로 남기지 않아 다음 요청에서 복구한다.
                if pages and (query != game['wiki_title'] or own):
                    save_cache(path, {'game_id':game['id'], 'query':query, 'pages':pages,
                        'chunk_signature':f'{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}', 'audit':record})
            except Exception as exc:
                # API 키나 요청 헤더가 포함될 수 있는 예외 문자열은 로그에도 기록하지 않는다.
                log.warning('collection_failed game=%s error_type=%s', game['id'], type(exc).__name__)
                audit.append({'query':query, 'error':type(exc).__name__})
    progress(f'문서 {len(set(titles))}건 확보')
    return {'titles':list(dict.fromkeys(titles)), 'audit':audit}
