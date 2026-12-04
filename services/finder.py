import json
from rag.model import json_list
from rag.prompts import FINDER

def find_games(condition, games, store, model):
    docs = store.meta.similarity_search(condition,k=min(15,len(games)))
    candidates = {d.metadata['game_id']:d.page_content for d in docs}
    selected = json_list(model,FINDER + json.dumps({'condition':condition,
        'candidates':[{'id':gid,'text':text} for gid,text in candidates.items()]},ensure_ascii=False),
        lambda a: all(isinstance(x,dict) and x.get('id') in candidates and isinstance(x.get('reason'),str) for x in a),[])
    lookup = {g['id']:g for g in games}
    result, seen = [], set()
    for row in selected:
        if row['id'] not in seen:
            result.append({'game':lookup[row['id']], 'reason':row['reason']})
            seen.add(row['id'])
    return result
