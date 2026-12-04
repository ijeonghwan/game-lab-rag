"""대표 질문의 실제 자체 문서 원본을 키 없이 준비한다. 테스트 가짜 데이터가 아니다."""
from datetime import datetime,timezone
from config import DATA
from prep.game_text import load_games
from prep.wiki_client import fetch_page
from rag.collect import cache_path,save_cache

def main():
    games = load_games()
    for title in ['마인크래프트','리그 오브 레전드','다크 소울','브레스 오브 더 와일드','스타크래프트 II']:
        game = next((g for g in games if title in g['title']),None)
        if not game:
            print(f'목록 없음: {title}')
            continue
        page = fetch_page(game['wiki_title'])
        if not page:
            print(f'본문 없음: {title}')
            continue
        page['collected_at'] = datetime.now(timezone.utc).isoformat()
        save_cache(cache_path(game['id'],game['wiki_title'],DATA/'wiki_seed'),
            {'game_id':game['id'],'query':game['wiki_title'],'pages':[page],
             'chunk_signature':None,'origin':'public_wikipedia_seed'})
        print(f"원문 저장: {page['title']} · {len(page['text'])}자",flush=True)

if __name__=='__main__':
    main()
