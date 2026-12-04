import streamlit as st
from services.research import compare_search,run_comparison,comparison_markdown

def render_research(game,store,model,can_ask,search_type,k,render_sources,safe_error):
    st.subheader('검색·답변 비교 실험실')
    st.write('같은 질문의 검색 결과와 RAG 전후 답변을 비교합니다. 결과를 Markdown으로 내려받을 수 있습니다.')
    if not game:
        st.info('왼쪽에서 비교할 게임을 먼저 선택하세요.')
        return
    st.caption(f"대상: {game['title']} · 검색 방식 {search_type} · Top-k {k}")
    with st.form('research_form'):
        question = st.text_input('비교할 질문',placeholder='이 게임의 출시 배경은?')
        a,b = st.columns(2)
        search = a.form_submit_button('검색 결과만 비교',disabled=not can_ask)
        answers = b.form_submit_button('RAG 전후 답변 비교',disabled=not can_ask)
    if (search or answers) and question.strip():
        try:
            if answers:
                with st.status('답변 비교 중',expanded=True) as status:
                    result = run_comparison(store,model,game,question,search_type,k,
                        lambda label:status.update(label=label))
                    status.update(label='비교 완료',state='complete',expanded=False)
                st.session_state.answer_comparison = result
            with st.spinner('유사도 검색과 MMR 결과를 비교하는 중…'):
                st.session_state.search_comparison = (game['id'],compare_search(store,game,question,k))
        except Exception as exc:
            safe_error(exc)
    saved = st.session_state.get('search_comparison')
    if saved and saved[0]==game['id']:
        result = saved[1]
        st.caption(f"비교 질문: {result['question']} · 이 결과의 Top-k: {result['top_k']}")
        for column,kind in zip(st.columns(2),('similarity','mmr')):
            with column:
                st.markdown('**'+('유사도 검색' if kind=='similarity' else 'MMR 다양성 검색')+'**')
                row = result[kind]
                st.caption(f"외부 청크 {row['chunks']}개 · 문서 {row['documents']}개")
                st.dataframe([{'출처':s['source_type'],'문서':s['title'],'청크':s.get('chunk_index','—'),
                    '본문':s['text'][:180]} for s in row['sources']],hide_index=True,width='stretch')
        st.info(f"두 검색에서 공통으로 선택된 외부 청크: {result['overlap']}개. 문서가 적으면 두 방식의 결과가 같을 수 있습니다.")
    result = st.session_state.get('answer_comparison')
    if result and result['game_id']==game['id']:
        st.caption(f"답변 비교 질문: {result['question']} · {result['model']} · {result['search_type']} · Top-k {result['top_k']}")
        a,b = st.columns(2)
        with a:
            st.markdown('### RAG 없음')
            st.caption(f"{result['baseline_seconds']}초 · 외부 근거 미제공")
            st.markdown(result['baseline'])
        with b:
            st.markdown('### RAG 사용')
            st.caption(f"{result['rag_seconds']}초 · 실제 인용 {result['cited_count']}건")
            st.markdown(result['answer'])
            render_sources(result['answer'],result['sources'])
        st.caption('근거 개수는 사실 정확성 점수가 아닙니다. 원문과 대조해 정확성·근거 제시·모르는 사실 대응을 평가하세요.')
        st.download_button('비교 보고서 다운로드',comparison_markdown(result),
            file_name=f"rag_comparison_{game['id']}.md",mime='text/markdown')
