# 🎮 Game Lab

게임을 선택하면 Wikidata 메타데이터와 한국어 위키백과에서 근거를 찾아 답하는 Streamlit RAG 서비스입니다. 제공된 `step7_skeleton.py`의 게임 선택, 채팅, 상태 표시, 인용 UI를 실제 파이프라인으로 확장했습니다.

LLM은 GMS `https://gms.ssafy.io/gmsapi/api.openai.com/v1/responses`에 `gpt-6-luna`로 요청합니다. LangChain `use_responses_api=True`를 명시하여 검색어 추출·후보 선별·답변·가이드·조건 탐색에 동일하게 적용합니다. 텍스트와 대화 이력이 Responses의 `input`으로 전송되는지 테스트합니다. 임베딩은 별도의 `/embeddings` API를 사용합니다. [공식 Responses API 전환 문서](https://developers.openai.com/api/docs/guides/migrate-to-responses)를 참고했습니다.

## 실행 (Windows PowerShell)

**바로 실행:** 프로젝트 폴더의 `GameLab_실행.cmd`를 더블클릭하세요. 이미 실행 중이면 앱 화면을 열고, 처음이면 환경을 준비해 실행합니다. 앱에서 게임을 고른 뒤 화면 맨 아래 질문칸에 입력하고 Enter를 누릅니다. 색인이 없다면 왼쪽 `게임 검색 준비·갱신` 버튼을 누릅니다.

**새 기능:** 왼쪽 `검색 설정`에서 유사도/MMR·Top-k를 바로 변경합니다. `검색·답변 비교`는 두 검색의 청크와 RAG 전후 답변을 비교하고 보고서를 내려받습니다. `내 게임 자료 추가`는 텍스트 PDF를 게임에 연결해 파일명·쪽수로 인용합니다. 대화에도 근거를 포함한 Markdown 다운로드가 있습니다.

프로젝트 폴더에서 실행합니다. Python 3.10 이상이 필요합니다. 이번 작업 환경은 Python 3.12입니다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # .env가 없을 때 한 번만 실행
```

`.env`에 `GMS_KEY`와 영문 `WIKI_CONTACT`를 직접 넣습니다. 키는 코드·채팅·Git에 넣지 않습니다. 모델과 GMS 엔드포인트는 `.env.example`에서 변경할 수 있습니다. 교육 계정이 해당 모델의 호출을 허용하는지 확인해 주세요.

```powershell
# 제출 데이터가 이미 있으면 수집 단계는 건너뛸 수 있습니다.
.\.venv\Scripts\python.exe -m prep.fetch_games --limit 160 --with-intros
.\.venv\Scripts\python.exe -m prep.repair_labels
.\.venv\Scripts\python.exe -m prep.enrich_directors
.\.venv\Scripts\python.exe -m scripts.build_meta_index
# 같은 명령을 재실행해 게임 수와 메타 색인 수가 유지되는지 확인
.\.venv\Scripts\python.exe -m scripts.build_meta_index
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

또는 `run.ps1`을 실행합니다. 키가 없어도 데이터 목록과 화면은 열리며 질문/찾기/가이드 생성 버튼은 비활성화됩니다. 키 없는 모드에서 가짜 답변이나 가짜 임베딩을 쓰지 않습니다.

## 기능

- F2001–F2002: Wikidata 목록·속성 수집, 게임당 한 문서, QID 업서트.
- F2003–F2005: 검색어 JSON 추출 → 후보 번호 선별 → 자체 문서 우선 수집 → Chroma 청킹. JSON 파싱은 한 번 재요청 후 기본값 사용.
- F2006–F2008: 선택 게임 메타 우선, 위키 game_id 필터, 중복 제거, LangGraph retrieve → generate, 실제 인용된 근거만 원문 링크와 표시.
- F2009–F2012: 게임별 대화 보존, 시리즈 가이드, 자연어 조건 탐색, 콜백으로 게임 전환, 진행 상태·빈 상태 안내.
- 심화 F2014: 화면에서 similarity/MMR·Top-k 전환, 같은 질문의 문서·청크 비교. F2015: RAG 전후 답변 비교와 Markdown 다운로드, 대표 질문 6개의 실제 GMS 결과를 `docs/rag_comparison.md`에 포함.
- 심화 F2016: 위키백과+PDF를 함께 색인, PDF 파일명·쪽수·이용 조건 표시. 같은 파일을 같은 게임에 다시 넣으면 기존 색인 재사용. 개인 PDF와 원문 캐시는 Git·ZIP 제외.
- F2013(별도 HTML/CSS/JS 프런트엔드)은 미구현이며 Streamlit을 유지했습니다. 실측 및 남은 검증은 `docs/validation.md`를 확인합니다.

## 폴더

```text
app.py / config.py        화면과 설정
prep/                    Wikidata·위키백과·도메인 텍스트
store/vector_store.py    Chroma 저장, 청킹, similarity/MMR 검색
rag/                     프롬프트, 수집 캐시, 인용 검증, LangGraph
services/                조건 탐색, 시리즈 가이드
scripts/                 메타 색인, 위키 재색인, 비교 실험
ui/                      검색 실험실, PDF 자료 관리 화면
data/games.json          실제 수집 게임 목록
data/wiki_cache/         첫 질문 이후 저장되는 문서 원본 JSON
data/wiki_seed/          공개 위키백과 대표 게임 5건의 실제 원문 (오프라인 재색인용)
docs/                    요구사항 대조, 설계, 검증 상태
tests/                   키 없는 로컬 검증
```

## 테스트와 실험

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
# 아래는 GMS 키와 실제 메타 색인이 있어야 실행 가능
.\.venv\Scripts\python.exe -m scripts.evaluate --mode rag
.\.venv\Scripts\python.exe -m scripts.evaluate --mode mmr
# CHUNK_SIZE 등을 바꾼 뒤 캐시 원문으로 재색인
.\.venv\Scripts\python.exe -m scripts.reindex_wiki
```

테스트는 임시 DB에서만 결정적 테스트 벡터와 모의 응답을 사용합니다. 실제 모델 답변의 정확성을 테스트 통과로 대신하지 않습니다. 비교 JSON의 `human_accuracy_check`는 사람이 원문과 대조할 때까지 미확인입니다. MMR 비교는 먼저 RAG 평가나 앱 질문으로 해당 게임의 위키 자료를 모은 뒤 실행합니다.

## 캐시와 운영

게임 ID+검색어의 SHA-256 파일명으로 원문 JSON을 보존합니다. 성공적으로 수집·색인한 검색어만 캐시합니다. 같은 검색어는 위키 API를 다시 호출하지 않습니다. 수집이 0건이거나 자체 문서 수집이 실패하면 다음에 재시도합니다. 캐시는 서버 로컬 디스크에 저장되며 한 서버 프로세스의 세션은 잠금으로 동시 접근을 직렬화합니다. 여러 서버 프로세스의 공유 저장소 운영은 대상이 아닙니다.

청크 설정을 바꾸면 캐시된 본문을 다시 나눕니다. 줄어든 청크의 꼬리 ID는 삭제합니다. 임베딩 모델을 바꾸면 기존 DB와 벡터 호환성이 없을 수 있으므로 서버를 종료하고 `.chroma`를 백업/이동한 뒤 두 색인을 새로 만드세요.

외부 요청 간격은 연락처가 있을 때 0.5초, 없을 때 6.1초로 설정했습니다. 429의 Retry-After(초 또는 HTTP 날짜)를 따르고 최대 네 번 재시도합니다. 연락처 없는 대량 수집은 오래 걸립니다. 15초/2분 응답 시간 목표는 실제 GMS 키를 이용한 추가 측정 대상입니다.

## 데이터 출처·이용 조건

`data/wiki_seed/`에는 대표 게임 5개 자체 문서의 실제 원문이 포함되어 있습니다. 첫 질문에서 해당 원문을 재사용해 색인하고, 추가 관련 문서는 API로 수집합니다. 갱신은 `python -m scripts.prepare_wiki_seed`로 수행합니다. 상세 속성의 누락은 데이터 출처에서 확인되지 않은 상태이며 조건 탐색에서 추측으로 채우지 않습니다.

- [Wikidata](https://www.wikidata.org/): 메타데이터 **CC0 1.0**. 게임 ID의 원문 링크 제공.
- [한국어 위키백과](https://ko.wikipedia.org/): 문서 본문 **CC BY-SA 4.0**. 답변 근거에 원문 링크 제공. 본문을 재배포할 경우 출처·작성자 이력과 라이선스 조건을 유지해야 합니다.
- [LangGraph Graph API](https://reference.langchain.com/python/langgraph/graph), [LangChain Chroma 구현](https://github.com/langchain-ai/langchain/blob/master/libs/partners/chroma/langchain_chroma/vectorstores.py), [MediaWiki TextExtracts](https://www.mediawiki.org/wiki/Extension:TextExtracts)를 참고했습니다.

상세 데이터 수집 결과와 라이선스는 `data/SOURCES.md`, 제한 및 미검증 항목은 `docs/validation.md`에 기록합니다. `.env`, `.venv`, `.chroma`와 개인 연락처가 포함될 수 있는 런타임 캐시는 Git/제출 ZIP에서 제외합니다.
