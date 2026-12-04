from typing import TypedDict
import json
from langgraph.graph import StateGraph, START, END
import config
from rag.collect import collect_documents
from rag.model import text_content
from rag.prompts import ANSWER
from rag.citations import validate_citations

class RagState(TypedDict, total=False):
    game: dict
    question: str
    history: list
    sources: list
    answer: str
    collection: dict
    search_type: str
    top_k: int

def generate_answer(model, game, question, history, sources):
    if not sources:
        return '문서에서 확인되지 않습니다.'
    context = '\n\n'.join(f"[근거 {i}] ({s['source_type']}) {s['title']}\n{s['text']}" for i,s in enumerate(sources,1))
    payload = [{'role':'system','content':ANSWER + '\n[문서]\n' + context}]
    payload += [{'role':m['role'], 'content':m['content']} for m in history[-config.HISTORY_TURNS*2:]
                if m.get('role') in ('user','assistant')]
    payload.append({'role':'user','content':json.dumps({'game':game['title'], 'question':question}, ensure_ascii=False)})
    answer = text_content(model.invoke(payload)).strip()
    if not answer:
        raise RuntimeError('모델이 빈 응답을 반환했습니다.')
    return validate_citations(answer,sources)

def build_graph(store, model, progress=lambda _: None):
    def retrieve(state):
        collection = collect_documents(state['game'],state['question'],model,store,state.get('history',[]),progress)
        progress('근거 검색')
        return {'sources':store.retrieve(state['game'],state['question'],
            search_type=state.get('search_type'),k=state.get('top_k')), 'collection':collection}
    def generate(state):
        progress('답변 생성')
        return {'answer':generate_answer(model,state['game'],state['question'],state.get('history',[]),state['sources'])}
    graph = StateGraph(RagState)
    graph.add_node('retrieve',retrieve)
    graph.add_node('generate',generate)
    graph.add_edge(START,'retrieve')
    graph.add_edge('retrieve','generate')
    graph.add_edge('generate',END)
    return graph.compile()
