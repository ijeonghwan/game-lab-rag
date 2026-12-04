from pathlib import Path
import threading
import config
from prep.pdf_documents import extract_pdf_pages
from rag.collect import read_cache,save_cache

_lock = threading.RLock()

def import_pdf(game,data,filename,store,source_url='',license_note='',progress=lambda _:None):
    fingerprint,pages = extract_pdf_pages(data,filename,source_url,license_note)
    root = config.DATA/'pdf_cache'/game['id']
    path = root/(fingerprint+'.json')
    signature = f'{config.CHUNK_SIZE}:{config.CHUNK_OVERLAP}'
    with _lock:
        previous = read_cache(path)
        existing = store.wiki.get(where={'game_id':game['id']})
        indexed_pages = {str(m.get('page_id')) for m in existing['metadatas']}
        complete = all(str(p['page_id']) in indexed_pages for p in pages)
        if previous and complete and previous.get('chunk_signature')==signature and previous.get('source_url')==source_url and previous.get('license_note')==license_note:
            return {'pages':len(pages),'chunks':sum(m.get('page_id') in {p['page_id'] for p in pages} for m in existing['metadatas']), 'cached':True}
        chunks = 0
        for i,page in enumerate(pages,1):
            progress(f'PDF {i}/{len(pages)}쪽 색인')
            chunks += store.index_page(game,page,'사용자 추가 PDF')
        save_cache(path,{'game_id':game['id'],'pages':pages,'source_url':source_url,
            'license_note':license_note,'chunk_signature':signature})
        return {'pages':len(pages),'chunks':chunks,'cached':False}
