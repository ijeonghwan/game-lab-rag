from collections import defaultdict
from rag.collect import collect_documents
from rag.graph import generate_answer
from rag.prompts import GUIDE
from store.vector_store import deduplicate

def series_groups(games):
    groups = defaultdict(list)
    for game in games:
        for series in game.get('series',[]):
            groups[series].append(game)
    return {s:members for s,members in sorted(groups.items()) if len(members)>1}

def create_guide(series,members,store,model,progress=lambda _:None):
    sources = [store.metadata_source(g) for g in members]
    # 큰 시리즈는 메타 전체 + 최대 3작품의 외부 근거로 수집 시간을 제한한다.
    for game in sorted(members,key=lambda g:str(g.get('year','9999')))[:3]:
        collect_documents(game, series + ' 시리즈 출시 순서 스토리 연결',model,store,progress=progress)
        sources.extend(store.retrieve(game,series + ' 시리즈 스토리',k=3)[1:])
    sources = deduplicate(sources)
    answer = generate_answer(model,{'title':series},GUIDE,[],sources)
    return {'answer':answer,'sources':sources}
