"""python -m scripts.build_meta_index 또는 python scripts/build_meta_index.py"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prep.game_text import load_games, game_text
from rag.model import get_embeddings
from store.vector_store import Store

def main():
    games = load_games()
    if len(games)<100:
        raise SystemExit('게임이 100건 미만입니다. python -m prep.fetch_games를 먼저 실행하세요.')
    store = Store(get_embeddings())
    count = store.index_games(games)
    print(f'로드: {len(games)}건 / 전체 메타 색인: {count}건')
    print(game_text(games[0]))

if __name__ == '__main__':
    main()
