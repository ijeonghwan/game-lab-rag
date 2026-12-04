"""python -m prep.fetch_games --limit 160 [--with-intros]"""
import argparse
import json
from urllib.parse import unquote
from config import DATA
from prep.wiki_client import request_json, API

ENDPOINT = 'https://query.wikidata.org/sparql'
PREFIX = '''PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX schema: <http://schema.org/>
PREFIX bd: <http://www.bigdata.com/rdf#>'''

def sparql(query):
    return request_json(ENDPOINT, {'query': PREFIX + '\n' + query, 'format': 'json'})['results']['bindings']

def fetch_games(limit=160, with_intros=False, supplement_only=False):
    rows = [] if supplement_only else sparql('''SELECT ?g ?article ?sitelinks WHERE {
      ?g wdt:P31 wd:Q7889 ; wikibase:sitelinks ?sitelinks .
      ?article schema:about ?g ; schema:isPartOf <https://ko.wikipedia.org/> .
    } ORDER BY DESC(?sitelinks) LIMIT ''' + str(int(limit)))
    # 이전 배포본에 보충된 Q99431276은 게임이 아니라 시리즈 항목이므로 교체한다.
    games = {g['id']:g for g in json.loads((DATA/'games.json').read_text(encoding='utf-8')) if g['id']!='Q99431276'} if supplement_only else {}
    for row in rows:
        gid = row['g']['value'].rsplit('/', 1)[-1]
        title = unquote(row['article']['value'].split('/wiki/')[-1]).replace('_', ' ')
        games[gid] = {'id': gid, 'title': title, 'wiki_title': title,
                      'wiki_url': row['article']['value'], 'original_title': '', 'year': '',
                      **{k: [] for k in ('developers','publishers','genres','platforms','modes','series')}, 'intro': ''}
    # 대표 검증 질문에 필요한 작품이 인기순 160건에서 빠지는 경우 실제 위키 ID로 보충.
    added = []
    supplement = request_json(API, {'action':'query','prop':'pageprops|info',
        'titles':'다크 소울 (비디오 게임)|스타크래프트 II: 자유의 날개','ppprop':'wikibase_item',
        'inprop':'url','redirects':1,'format':'json','formatversion':2})
    for page in supplement.get('query',{}).get('pages',[]):
        gid = page.get('pageprops',{}).get('wikibase_item')
        if not gid or gid in games or page.get('missing'):
            continue
        games[gid] = {'id':gid,'title':page['title'],'wiki_title':page['title'],
            'wiki_url':page['fullurl'],'original_title':'','year':'','intro':'',
            **{k:[] for k in ('developers','publishers','genres','platforms','modes','series')}}
        added.append(gid)
    properties = {'P178':'developers', 'P123':'publishers', 'P136':'genres',
                  'P400':'platforms', 'P404':'modes', 'P179':'series', 'P577':'year','P57':'directors'}
    for game in games.values():
        game.setdefault('directors',[])
    ids = added if supplement_only else list(games)
    for start in range(0, len(ids), 20):
        values = ' '.join('wd:' + x for x in ids[start:start+20])
        # UNION형 속성 조회로 개발사 × 플랫폼 × 장르의 카테시안 곱을 피한다.
        clauses = ' UNION '.join('{ ?g wdt:' + prop + ' ?value . BIND("' + prop + '" AS ?prop) }' for prop in properties)
        query = '''SELECT ?g ?prop ?value ?valueLabel WHERE { VALUES ?g { ''' + values + ' } { ' + clauses + ''' }
          SERVICE wikibase:label { bd:serviceParam wikibase:language "ko,en,mul". } }'''
        for row in sparql(query):
            game = games[row['g']['value'].rsplit('/', 1)[-1]]
            field = properties[row['prop']['value']]
            value = row.get('valueLabel', row['value'])['value']
            if field == 'year':
                year = value[:4]
                if not game['year'] or year < game['year']:
                    game['year'] = year
            elif value not in game[field]:
                game[field].append(value)
        for row in sparql('''SELECT ?g ?label WHERE { VALUES ?g { ''' + values + ''' }
          ?g <http://www.w3.org/2000/01/rdf-schema#label> ?label . FILTER(LANG(?label) IN ("en","mul")) }'''):
            games[row['g']['value'].rsplit('/',1)[-1]]['original_title'] = row['label']['value']
        print(f'속성 수집: {min(start+20,len(ids))}/{len(ids)}', flush=True)
    if with_intros:
        all_games = [games[gid] for gid in ids]
        for start in range(0,len(all_games),20):
            batch = all_games[start:start+20]
            result = request_json(API, {'action':'query','prop':'extracts',
                'titles':'|'.join(g['wiki_title'] for g in batch),'explaintext':1,
                'exintro':1,'exlimit':20,'format':'json','formatversion':2})
            intros = {p['title']:p.get('extract','').split('\n')[0][:400]
                      for p in result.get('query',{}).get('pages',[])}
            for game in batch:
                game['intro'] = intros.get(game['wiki_title'],'')
            print(f'소개 수집: {min(start+20,len(all_games))}/{len(all_games)}',flush=True)
    result = list(games.values())
    if len(result) < 100:
        raise RuntimeError(f'최소 100건에 미달합니다: {len(result)}건. 원본 파일은 덮어쓰지 않습니다.')
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / 'games.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)
    print(f'{len(result)}건 저장: {path}')
    return result

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--limit', type=int, default=160)
    p.add_argument('--with-intros', action='store_true')
    p.add_argument('--supplement-only', action='store_true', help='기존 games.json에 대표 검증 작품만 보충')
    args = p.parse_args()
    fetch_games(args.limit, args.with_intros, args.supplement_only)
