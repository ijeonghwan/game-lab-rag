"""step7_skeleton.py의 게임 선택·채팅·상태·인용 UI를 실제 RAG로 확장."""
import logging
import os
import time
import streamlit as st
import config
from prep.game_text import load_games, joined
from rag.citations import cited_sources

st.set_page_config(page_title='Game Lab | 근거로 탐색하는 게임', page_icon='🎮', layout='wide')
logging.basicConfig(level=logging.WARNING)
log = logging.getLogger(__name__)

@st.cache_resource
def resources():
    from rag.model import get_model, get_embeddings
    from store.vector_store import Store
    return Store(get_embeddings()),get_model()

def render_sources(answer,sources):
    used = cited_sources(answer,sources)
    if not used:
        st.caption('ⓘ 답변에 인용된 근거가 없습니다.')
        return
    with st.expander(f'답변에 사용한 근거 {len(used)}건'):
        for number,source in used:
            st.badge(source['source_type'])
            st.write(f"[근거 {number}] {source['title']}")
            if source.get('file_name'):
                st.caption(f"파일: {source['file_name']} · {source.get('page_number','?')}쪽")
            if source.get('url','').startswith(('https://','http://')):
                st.link_button('원문 열기',source['url'])
            if source.get('license'):
                st.caption('이용 조건: '+source['license'])
            st.caption(source['text'][:250])

def render_trace(message):
    if 'elapsed_seconds' in message:
        st.caption(f"{message['elapsed_seconds']}초 · {message.get('search_type','similarity')} · Top-k {message.get('top_k',5)}")
    collection = message.get('collection')
    if collection:
        with st.expander('수집한 자료와 캐시 사용 확인'):
            st.write(' · '.join(collection['titles']) or '추가로 확보한 위키 문서가 없습니다.')
            st.dataframe([{'검색어':r['query'],'처리':'캐시 재사용' if r.get('cached') else ('수집 오류' if r.get('error') else '새로 수집'),
                '선택 문서':', '.join(r.get('selected',[]))} for r in collection['audit']],hide_index=True)

def choose_game(gid):
    st.session_state.game = gid
    st.session_state.page = '질문하기'

def choose_page():
    if st.session_state.main_nav:
        st.session_state.page = st.session_state.main_nav

def safe_error(exc):
    log.warning('operation_failed error_type=%s',type(exc).__name__)
    st.error('처리하지 못했습니다. API 키·모델 설정과 네트워크를 확인한 뒤 다시 시도해 주세요.')

st.title('🎮 Game Lab')
st.caption('게임의 세계를 탐색하고, 모든 답의 출처를 확인하세요.')
try:
    games = load_games()
except Exception as exc:
    safe_error(exc)
    st.stop()
lookup = {g['id']:g for g in games}
st.session_state.setdefault('chats',{})
ready = False
store = model = None
if os.getenv('GMS_KEY','').strip():
    try:
        store,model = resources()
        ready = True
    except Exception as exc:
        safe_error(exc)

with st.sidebar:
    st.header('GAME LIBRARY')
    counts = store.counts() if ready else {'meta':0,'wiki':0}
    a,b = st.columns(2)
    a.metric('게임 색인',counts['meta'])
    b.metric('위키 청크',counts['wiki'])
    st.caption(f'게임 목록 {len(games)}건 · Wikidata / 한국어 위키백과')
    gid = st.selectbox('질문할 게임',list(lookup),key='game',index=None,
        placeholder='게임을 선택하세요',format_func=lambda x:f"{lookup[x]['title']} ({lookup[x].get('year') or '연도 미확인'})")
    page = st.radio('둘러보기',['질문하기','게임 찾기','시리즈 입문 가이드','검색·답변 비교','내 게임 자료 추가'],key='page')
    with st.expander('검색 설정'):
        search_type = st.selectbox('검색 방식',['similarity','mmr'],
            index=0 if config.SEARCH_TYPE=='similarity' else 1,
            format_func=lambda x:'유사도 검색' if x=='similarity' else 'MMR · 근거 다양성',key='search_type')
        top_k = st.number_input('외부 근거 수 (Top-k)',min_value=1,max_value=20,
            value=min(20,config.TOP_K_WIKI),step=1,key='top_k')
        st.caption('현재 대화·비교 실험에 바로 적용됩니다. 기본 게임 메타 근거 1건은 별도로 포함됩니다.')
    if st.button('현재 게임 대화 지우기',width='stretch',disabled=not gid):
        st.session_state.chats[gid] = []
    if st.button('게임 검색 준비·갱신',disabled=not ready or not games,width='stretch'):
        try:
            with st.spinner('게임 메타데이터를 색인하는 중…'):
                store.index_games(games)
            st.rerun()
        except Exception as exc:
            safe_error(exc)
    st.divider()
    st.caption('메타데이터: CC0 1.0 · 위키백과: CC BY-SA 4.0')
    if not os.getenv('WIKI_CONTACT'):
        st.warning('.env에 영문 WIKI_CONTACT를 넣어 주세요. 없으면 수집 속도가 제한됩니다.')

if not ready:
    st.info('.env에 GMS_KEY를 넣어 주세요. 키를 입력한 뒤 앱을 다시 시작하세요.')
if not games:
    st.warning('게임 목록이 없습니다. python -m prep.fetch_games --with-intros를 먼저 실행하세요.')
if ready and not counts['meta']:
    st.warning('왼쪽의 게임 검색 준비·갱신 버튼을 눌러 첫 검색을 준비하세요.')
can_ask = ready and counts['meta']>0
st.session_state.main_nav = page
st.pills('바로가기',['질문하기','게임 찾기','시리즈 입문 가이드','검색·답변 비교','내 게임 자료 추가'],
    key='main_nav',on_change=choose_page)

if page == '질문하기':
    if not gid:
        st.subheader('어떤 게임이 궁금한가요?')
        st.write('① 게임 선택 → ② 화면 아래 질문 입력 → ③ Enter로 질문 보내기')
        st.caption('아래 게임 버튼을 눌러 바로 시작하거나, 게임 찾기에서 원하는 조건을 입력하세요.')
        if can_ask:
            st.success(f"게임 {counts['meta']}건 검색 준비 완료 · {config.LLM_MODEL}")
        st.info('예: 마인크래프트는 마이크로소프트가 언제, 얼마에 인수했어?')
        for game in games[:6]:
            st.button(f"{game['title']} · {game.get('year','')}",key='pick_'+game['id'],
                      on_click=choose_game,args=(game['id'],))
    else:
        game = lookup[gid]
        st.subheader(game['title'])
        st.caption(' · '.join([str(game.get('year') or '연도 미확인'),joined(game.get('genres',[])[:3])]))
        if game.get('intro'):
            st.write(game['intro'])
        with st.expander('게임 기본 정보 · 플랫폼과 개발사'):
            for label,key in [('개발사','developers'),('디렉터','directors'),('플랫폼','platforms'),('게임 모드','modes'),('시리즈','series')]:
                st.write(f'{label}: {joined(game.get(key))}')
            st.link_button('위키백과에서 게임 보기',game['wiki_url'])
        messages = st.session_state.chats.setdefault(gid,[])
        if not messages:
            st.info('화면 맨 아래 입력칸에 질문을 쓰고 Enter를 누르세요. 예: 이 게임은 누가 개발했어?')
        for message in messages:
            with st.chat_message(message['role']):
                st.markdown(message['content'])
                if message['role']=='assistant':
                    render_sources(message['content'],message.get('sources',[]))
                    render_trace(message)
        if messages:
            from services.export import conversation_markdown
            st.download_button('근거 포함 대화 다운로드',conversation_markdown(game,messages),
                file_name=f"game_lab_{gid}.md",mime='text/markdown')
        question = st.chat_input('출시 배경, 개발사, 시리즈에 대해 물어보세요',disabled=not can_ask)
        if question:
            history = list(messages)
            messages.append({'role':'user','content':question})
            with st.chat_message('user'):
                st.write(question)
            with st.chat_message('assistant'):
                try:
                    from rag.graph import build_graph
                    started = time.perf_counter()
                    with st.status('검색어 추출',expanded=True) as status:
                        def progress(label):
                            status.update(label=label)
                            st.write(label)
                        with st.spinner('근거를 찾고 답변을 만드는 중…'):
                            result = build_graph(store,model,progress).invoke({'game':game,
                                'question':question,'history':history,'search_type':search_type,'top_k':int(top_k)})
                        status.update(label=f"문서 {len(result['collection']['titles'])}건 확보 · 답변 완료",state='complete',expanded=False)
                    if not result['collection']['titles']:
                        st.info('관련 위키 문서를 찾지 못했습니다. 현재 메타데이터에서만 답변합니다. 질문을 바꿔 보세요.')
                    st.markdown(result['answer'])
                    render_sources(result['answer'],result['sources'])
                    messages.append({'role':'assistant','content':result['answer'],'sources':result['sources'],
                        'collection':result['collection'],'elapsed_seconds':round(time.perf_counter()-started,2),
                        'search_type':search_type,'top_k':int(top_k)})
                    st.rerun()
                except Exception as exc:
                    safe_error(exc)
elif page == '게임 찾기':
    st.subheader('원하는 플레이 경험을 찾아보세요')
    with st.form('finder'):
        condition = st.text_input('어떤 게임을 찾으세요?',placeholder='친구와 협동할 수 있는 스위치 게임')
        submit = st.form_submit_button('조건으로 검색',disabled=not can_ask)
    if submit and condition.strip():
        try:
            from services.finder import find_games
            with st.spinner('게임 메타데이터에서 조건을 확인하는 중…'):
                st.session_state.finder_results = find_games(condition,games,store,model)
        except Exception as exc:
            st.session_state.finder_results = []
            safe_error(exc)
    if 'finder_results' in st.session_state:
        results = st.session_state.finder_results
        if not results:
            st.info('조건에 맞는 게임을 찾지 못했습니다.')
        for result in results:
            game = result['game']
            with st.container(border=True):
                st.subheader(game['title'])
                st.caption(f"{game.get('year','')} · {joined(game.get('genres'))} · {joined(game.get('platforms'))}")
                st.write(result['reason'])
                st.button('이 게임에 질문하기',key='ask_'+game['id'],on_click=choose_game,args=(game['id'],))
elif page == '시리즈 입문 가이드':
    st.subheader('시리즈, 어디서 시작할까요?')
    from services.series_guide import series_groups,create_guide
    groups = series_groups(games)
    if not groups:
        st.info('두 작품 이상 있는 시리즈가 없습니다. 게임 데이터를 준비해 주세요.')
    else:
        series = st.selectbox('시리즈 선택',list(groups))
        st.caption(f'목록에 포함된 작품 {len(groups[series])}개 · 출시순과 스토리 관계를 근거로 확인합니다.')
        if st.button('입문 가이드 만들기',disabled=not can_ask):
            try:
                with st.status('시리즈 자료 수집 중',expanded=True) as status:
                    result = create_guide(series,groups[series],store,model,
                                          lambda label:status.update(label=label))
                    status.update(label='시리즈 가이드 완료',state='complete',expanded=False)
                st.session_state.guide_result = (series,result)
            except Exception as exc:
                safe_error(exc)
        saved = st.session_state.get('guide_result')
        if saved and saved[0]==series:
            st.markdown(saved[1]['answer'])
            render_sources(saved[1]['answer'],saved[1]['sources'])
elif page == '검색·답변 비교':
    from ui.research import render_research
    render_research(lookup.get(gid),store,model,can_ask,search_type,int(top_k),render_sources,safe_error)
else:
    from ui.data_tools import render_data_tools
    render_data_tools(lookup.get(gid),games,store,ready,safe_error)
