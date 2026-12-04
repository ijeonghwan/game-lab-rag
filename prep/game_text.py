import json
from config import DATA

def load_games():
    path = DATA / 'games.json'
    if not path.exists():
        return []
    games = json.loads(path.read_text(encoding='utf-8'))
    ids = [g['id'] for g in games]
    if len(ids) != len(set(ids)):
        raise ValueError('중복 게임 ID가 있습니다.')
    return games

def joined(value):
    return ', '.join(value) if isinstance(value, list) else str(value or '미확인')

def game_text(game):
    fields = [('제목', 'title'), ('원제', 'original_title'), ('출시', 'year'),
              ('개발', 'developers'), ('디렉터', 'directors'), ('배급', 'publishers'), ('장르', 'genres'),
              ('플랫폼', 'platforms'), ('모드', 'modes'), ('시리즈', 'series'), ('소개', 'intro')]
    return ' | '.join(f'{label}: {joined(game.get(key))}' for label, key in fields)

def metadata(game):
    return {'game_id': game['id'], 'title': game['title'], 'year': str(game.get('year', '')),
            **{k: joined(game.get(k)) for k in ('developers','directors', 'genres', 'platforms', 'modes', 'series')},
            'source_type': '게임 메타데이터', 'url': f"https://www.wikidata.org/wiki/{game['id']}"}
