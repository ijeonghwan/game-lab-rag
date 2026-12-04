import streamlit as st
from services.documents import import_pdf

def render_data_tools(game,games,store,ready,safe_error):
    st.subheader('내 게임 자료 추가')
    st.write('게임 공식 매뉴얼이나 공개 가이드 PDF를 추가하면 위키백과와 함께 검색합니다.')
    if not game:
        st.info('왼쪽에서 자료를 연결할 게임을 먼저 선택하세요.')
        return
    st.caption(f"연결할 게임: {game['title']}")
    if not ready:
        st.info('GMS 키를 설정한 뒤 PDF 자료를 색인할 수 있습니다.')
    with st.form('pdf_import'):
        upload = st.file_uploader('게임 자료 PDF',type=['pdf'],max_upload_size=10,disabled=not ready)
        source_url = st.text_input('원문 웹 주소 (선택)',placeholder='https://공식사이트/매뉴얼.pdf')
        license_note = st.text_input('출처·이용 조건',placeholder='공식 매뉴얼 · 개인 학습용 등')
        consent = st.checkbox('이 자료를 사용할 권한이 있으며, 추출한 텍스트를 GMS로 보내 임베딩·답변에 사용하는 데 동의합니다.')
        submitted = st.form_submit_button('PDF를 이 게임의 근거에 추가',disabled=not ready)
    if submitted:
        if not upload or not consent or not license_note.strip():
            st.warning('PDF 파일, 출처·이용 조건, 자료 사용 동의를 확인해 주세요.')
        else:
            try:
                with st.status('PDF 본문을 읽는 중',expanded=True) as status:
                    result = import_pdf(game,upload.getvalue(),upload.name,store,source_url.strip(),
                        license_note.strip(),lambda label:status.update(label=label))
                    status.update(label='PDF 준비 완료',state='complete',expanded=False)
                st.success(f"{result['pages']}쪽 · {result['chunks']}개 청크 준비 완료"+(' (기존 색인 재사용)' if result['cached'] else ''))
                st.info('이제 질문하기에서 PDF 내용에 대해 질문하세요. 근거에 PDF 파일명과 쪽수가 표시됩니다.')
            except ValueError as exc:
                st.warning(str(exc))
            except Exception as exc:
                safe_error(exc)
    if ready:
        inventory = store.document_inventory(game['id'])
        st.markdown('### 이 게임의 수집 자료')
        if inventory:
            st.dataframe(inventory,hide_index=True,width='stretch')
        else:
            st.info('아직 수집한 외부 문서가 없습니다. 질문을 하거나 PDF를 추가하세요.')
    st.caption('텍스트 PDF 10MB·100쪽 이하를 지원합니다. 이미지 스캔본 OCR은 지원하지 않습니다. PDF 원본 파일은 저장하지 않고 추출 본문과 출처 정보를 서버 로컬에 보관합니다.')
