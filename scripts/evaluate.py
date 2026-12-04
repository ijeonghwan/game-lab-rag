"""실제 키로만 실행. 결과를 저장하되 사실 정확성을 자동 통과 처리하지 않는다."""
import argparse
import json
import time
from config import ROOT
from prep.game_text import load_games
from rag.model import get_model,get_embeddings,text_content
from rag.graph import build_graph
from store.vector_store import Store
from services.research import run_comparison,comparison_markdown,compare_search

CASES = [
 ('마인크래프트','마이크로소프트가 언제, 얼마에 인수했어?'),
 ('리그 오브 레전드','어떤 게임에서 시작된 장르야?'),
 ('다크 소울','디렉터가 그 전에 만든 게임은?'),
 ('브레스 오브 더 와일드','원래 어떤 기기용으로 개발됐어?'),
 ('스타크래프트 II','몇 부작이고 각 부제와 출시 연도는?'),
 ('마인크래프트','정식 후속작 마인크래프트 2의 출시일을 알려줘.')]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode',choices=['rag','mmr'],default='rag')
    p.add_argument('--case',help='특정 게임만 재평가하고 기존 결과는 보존')
    args = p.parse_args()
    games,model = load_games(),get_model()
    store = Store(get_embeddings())
    out = ROOT / 'docs' / ('rag_comparison.json' if args.mode=='rag' else 'mmr_comparison.json')
    results = json.loads(out.read_text(encoding='utf-8')) if args.case and out.exists() else []
    for title,question in CASES:
        if args.case and args.case not in title:
            continue
        results = [r for r in results if r.get('question')!=question]
        game = next((g for g in games if title in g['title']),None)
        if not game:
            results.append({'title':title,'status':'목록에 없음'})
            continue
        print(f'검증 중: {title} / {question}',flush=True)
        try:
            if args.mode=='rag':
                result = run_comparison(store,model,game,question,progress=lambda x:print('  '+x,flush=True))
                results.append(result)
            else:
                comparison = compare_search(store,game,question)
                results.append({'title':title,'question':question,
                    **{kind:[{'title':s['title'],'chunk':s.get('chunk_index'),'id':s['id']}
                        for s in comparison[kind]['sources']] for kind in ('similarity','mmr')}})
        except Exception as exc:
            results.append({'title':title,'question':question,'status':'실행 실패','error_type':type(exc).__name__})
        out = ROOT / 'docs' / ('rag_comparison.json' if args.mode=='rag' else 'mmr_comparison.json')
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        if args.mode=='rag':
            reports = [comparison_markdown(r) for r in results if 'baseline' in r]
            (ROOT/'docs'/'rag_comparison.md').write_text('\n\n---\n\n'.join(reports),encoding='utf-8')
        else:
            lines = ['# 유사도 검색 / MMR 비교','같은 질문·Top-k에서 문서 제목과 청크 ID를 비교합니다.']
            for row in results:
                lines.append('## '+row['title']+' · '+row['question'])
                for kind in ('similarity','mmr'):
                    lines.append('### '+kind)
                    lines.extend(f"- {s['title']} / 청크 {s['chunk']} / {s['id']}" for s in row.get(kind,[]))
            (ROOT/'docs'/'mmr_comparison.md').write_text('\n\n'.join(lines),encoding='utf-8')
    print(out)

if __name__=='__main__':
    main()
