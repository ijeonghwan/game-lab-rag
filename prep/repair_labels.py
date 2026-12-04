"""Wikidata의 언어 공통(mul) 레이블도 조회하여 빈 원제와 QID 표시를 보완."""
import json
import re
from config import DATA
from prep.game_text import load_games
from prep.wiki_client import request_json,fetch_page

def repair():
    games = load_games()
    wanted = {g['id'] for g in games if not g.get('original_title')}
    fields = ('developers','publishers','genres','platforms','modes','series')
    wanted.update(value for game in games for field in fields for value in game.get(field,[])
                  if re.fullmatch(r'Q\d+',value))
    labels = {}
    ids = sorted(wanted)
    for start in range(0,len(ids),50):
        data = request_json('https://www.wikidata.org/w/api.php',{'action':'wbgetentities',
            'ids':'|'.join(ids[start:start+50]),'props':'labels','languages':'ko|en|mul','format':'json'})
        labels.update({gid:entity.get('labels',{}) for gid,entity in data.get('entities',{}).items()})
    for game in games:
        if not game.get('original_title'):
            entry = labels.get(game['id'],{})
            game['original_title'] = next((entry[lang]['value'] for lang in ('en','mul') if lang in entry),'')
        for field in fields:
            game[field] = [next((labels[value][lang]['value'] for lang in ('ko','en','mul') if lang in labels.get(value,{})),value)
                           if value in labels else value for value in game.get(field,[])]
        if not game.get('intro'):
            page = fetch_page(game['wiki_title'])
            if page:
                game['intro'] = page['text'].split('\n')[0][:400]
    (DATA/'games.json').write_text(json.dumps(games,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f"원제 {sum(bool(g['original_title']) for g in games)}/{len(games)} · 소개 {sum(bool(g['intro']) for g in games)}/{len(games)}")

if __name__=='__main__':
    repair()
