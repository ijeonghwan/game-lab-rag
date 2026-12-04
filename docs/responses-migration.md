# Responses API 변경 · 2026-10-21

사용자가 제공한 GMS curl 예시에 맞춰 모델을 `gpt-6-luna`, 생성 API를 `/v1/responses`로 변경했습니다.

- `rag/model.py`: ChatOpenAI에 `use_responses_api=True` 명시.
- `config.py`, `.env.example`, 실제 `.env`: 기본 모델과 활성 모델을 `gpt-6-luna`로 변경. GMS 키와 연락처는 보존.
- 문자열과 system/user/assistant 이력 입력이 `/v1/responses`의 `input`으로 전달되고 응답 텍스트가 기존 `.content` 인터페이스로 처리되는지 모의 HTTP 전송 테스트 통과.
- 실제 GMS 요청 `Hello, World!`에 정상 응답 확인. 실제 사용 모델 `gpt-6-luna`, Responses API 활성화 확인.
- 기존 메타데이터 임베딩 162건은 앞선 사용자 설정 후 실제 생성 완료. 모델 변경을 위한 재색인은 필요하지 않음.
- RAG 사실 정확성, 조건 선별 정확성, 전체 성능과 MMR/RAG 비교는 별도 평가 대상. 이전 `validation.md`의 키 없는 초기 검증 기록과 구분.

참고: [OpenAI 공식 Responses API 전환 문서](https://developers.openai.com/api/docs/guides/migrate-to-responses). GMS의 해당 모델 접근 가능 여부는 실제 호출로 확인했습니다.
