# 요구사항 구현 대조표

GameLab 프로젝트명세서(2026-10-21)의 필수 F2001–F2012를 구현 대상으로 삼았습니다. 문서의 제출·업로드 지시는 자동 실행하지 않습니다.

후속 검토: 「AI코어프로젝트_2회차_요구사항정의서.pdf」와 대조해 F2014 검색 실험실, F2015 실제 질문 6건 비교, F2016 PDF 출처 결합을 추가했습니다. 아래 초기 확인 범위에서 발전한 내용은 `improvements.md`와 최신 `validation.md`를 우선 확인합니다.

| 요구사항 | 구현 | 확인 범위 |
|---|---|---|
| F2001 | prep/fetch_games.py, game_text.py | 실제 수집 결과는 SOURCES.md |
| F2002 | store/vector_store.py, scripts/build_meta_index.py | 실제 메타 162건 색인, 임시 Chroma 업서트 검증 |
| F2003 | rag/collect.py, prompts.py | JSON 재시도·기본값 테스트, 실제 대표 질문 6건의 수집 실행 |
| F2004 | prep/wiki_client.py, rag/collect.py | 자체 문서 우선, 캐시·검색 실패 보존 테스트 |
| F2005 | Store.index_page | 재청킹·잔여 청크 정리·게임 간 ID 격리 테스트 |
| F2006 | Store.retrieve | 직접 메타 조회, 필터·중복 제거, similarity/MMR 실행 |
| F2007 | rag/graph.py | 실제 LangGraph 두 노드+모의 모델 통합 검증 |
| F2008 | rag/citations.py, app.py | 묶음 인용·중복·잘못된 번호·무인용 테스트 |
| F2009 | app.py | A→B→A, 콜백 게임 선택, 대화 지우기 UI 테스트 |
| F2010 | services/series_guide.py | 구현, 실제 가이드 품질 미확인 |
| F2011 | services/finder.py | 구현, 실제 조건 선별 정확성 미확인 |
| F2012 | app.py | 키 누락·빈 상태·화면 전환 테스트 |
| F2014 | Store.retrieve, ui/research.py | 화면 설정·비교, 실제 질문 6건 청크 차이 기록 |
| F2015 | services/research.py, scripts/evaluate.py | 실제 질문 6건 비교 보고서, 독립 사람 평가 미수행 |
| F2016 | prep/pdf_documents.py, services/documents.py | 쪽별 PDF+위키 혼합 색인·인용, 임시 PDF 테스트 |
| NF2001 | 캐시·진행 상태·호출 수 제한 | 이번 대표 질문 6건 약 8~24초, 보편적 성능 보장 아님 |
| NF2002 | game_id+query 캐시 | 같은 검색어 두 번의 위키 호출 1회 확인 |
| NF2003–4 | .gitignore, 환경변수, 예외 타입 로그 | 키를 포함하지 않는 구성, UI 일반 안내 |
| NF2005 | prep/store/rag/services 모듈 | 도메인 수집·텍스트 구성 분리 |
| NF2006 | wiki_client.py | 전역 간격·Retry-After·4회 재시도 |
| NF2007 | README, data/SOURCES.md, 원문 링크 UI | 출처·라이선스 표기 |

F2013 별도 프런트엔드는 미구현 선택 기능입니다. '구현'과 정답률 검증은 구분하며 실제 개인 PDF를 GMS로 질의한 결과 및 시리즈/조건 탐색 정밀도는 남은 평가 대상입니다.
