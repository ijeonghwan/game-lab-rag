"""실제 Wikidata P57에서 게임 디렉터를 보충한다. 결측은 추정하지 않는다."""
import json
from config import DATA
from prep.game_text import load_games
from prep.fetch_games import sparql

def main():
    games = load_games()
    lookup = {g['id']:g for g in games}
    for game in games:
        game['directors'] = []
    for start in range(0,len(games),20):
        values = ' '.join('wd:'+g['id'] for g in games[start:start+20])
        query = '''SELECT ?g ?personLabel WHERE { VALUES ?g { '''+values+''' }
          ?g wdt:P57 ?person .
          SERVICE wikibase:label { bd:serviceParam wikibase:language "ko,en,mul". } }'''
        for row in sparql(query):
            game = lookup[row['g']['value'].rsplit('/',1)[-1]]
            name = row['personLabel']['value']
            if name not in game['directors']:
                game['directors'].append(name)
    path = DATA/'games.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(games,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(path)
    print(f"디렉터 정보 보유: {sum(bool(g['directors']) for g in games)}/{len(games)}건")

if __name__=='__main__':
    main()
