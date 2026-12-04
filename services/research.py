import time
from datetime import datetime,timezone
from rag.graph import build_graph
from rag.model import text_content
from rag.citations import cited_sources
import config

def compare_search(store,game,question,k=5):
    result = {}
    for kind in ('similarity','mmr'):
        sources = store.retrieve(game,question,search_type=kind,k=k)
        external = [s for s in sources if s['source_type']!='게임 메타데이터']
        result[kind] = {'sources':sources,'chunks':len(external),
                        'documents':len({(s['source_type'],s.get('file_name') or s['title']) for s in external})}
    left = {s['id'] for s in result['similarity']['sources'][1:]}
    right = {s['id'] for s in result['mmr']['sources'][1:]}
    result['overlap'] = len(left & right)
    result['question'] = question
    result['top_k'] = k
    return result

def run_comparison(store,model,game,question,search_type='similarity',k=5,progress=lambda _:None):
    progress('RAG 없는 답변 생성')
    started = time.perf_counter()
    baseline = text_content(model.invoke([{'role':'system','content':'한국어로 질문에 답하세요.'},
        {'role':'user','content':f"게임: {game['title']}\n질문: {question}"}]))
    baseline_seconds = time.perf_counter()-started
    started = time.perf_counter()
    result = build_graph(store,model,progress).invoke({'game':game,'question':question,
        'history':[],'search_type':search_type,'top_k':k})
    used = cited_sources(result['answer'],result['sources'])
    return {'game_id':game['id'],'game_title':game['title'],'question':question,
        'model':config.LLM_MODEL,'search_type':search_type,'top_k':k,
        'created_at':datetime.now(timezone.utc).isoformat(), 'baseline':baseline,
        'answer':result['answer'],'sources':result['sources'],'collection':result['collection'],
        'baseline_seconds':round(baseline_seconds,2),'rag_seconds':round(time.perf_counter()-started,2),
        'cited_count':len(used),'human_accuracy_check':'미평가'}

def comparison_markdown(result):
    lines = [f"# RAG 전후 비교: {result['game_title']}",f"질문: {result['question']}",
        f"모델: {result['model']} · 검색: {result['search_type']} · Top-k: {result['top_k']}",
        f"기본 답변 {result['baseline_seconds']}초 / RAG {result['rag_seconds']}초",
        '## RAG 없음',result['baseline'],'## RAG 사용',result['answer'],'## 실제 인용된 근거']
    for number,source in cited_sources(result['answer'],result['sources']):
        lines.append(f"- [근거 {number}] {source['source_type']} · {source['title']} · {source.get('url') or '파일 출처: '+source.get('file_name','')}")
    lines.extend(['## 평가','사실 정확성: 미평가 (원문 대조 필요)',
        f"근거 제시: {result['cited_count']}건 인용",'모르는 사실의 대응: 미평가 (정답 및 부재 사실 대조 필요)'])
    return '\n\n'.join(lines)
