# GELOTOLOGY LAB — 에이전트 행동 지침 (AGENTS.md)

이 문서는 `GELOTOLOGY_LAB` 프로젝트에서 작업하는 모든 AI 에이전트가 반드시 준수해야 하는 작업 규칙이다.

1. **세션 시작 시 필수 확인**:
   - `00_CONTROL/현재연구상태.md`를 가장 먼저 읽고 이전 작업 지점부터 이어간다.
   - `01_IDEA_LAB/아이디어함.md`에 미처리 사용자 아이디어가 있는지 확인한다.
2. **절대 금지**:
   - 논문, 저자, DOI, URL을 기억에 의존해 지어내지 않는다. 반드시 검색 API(OpenAlex/Crossref/PubMed 등) 또는 웹 검색으로 실제 확인된 정보만 기록한다.
   - 측정하지 않은 수치(예: 웃음 강도 0.85, 침묵 420ms 등)를 임의로 생성하지 않는다. 미측정 항목은 `미확인(unverified)`으로 남긴다.
   - 전문(Full text)을 읽지 않은 논문을 전문 분석한 것처럼 쓰지 않고 `abstract_only` 또는 `secondary_citation`으로 명시한다.
3. **사례 중심 & 분리 원칙**:
   - 모든 사례는 고유 ID(`COR-<TYPE>-<NUM>`)를 부여하고 `12_DATABASE/gelotology.sqlite`에 등록한다.
   - 자극(Stimulus), 전달 행위(Delivery), 맥락(Context), 수용자(Recipient), 실제 반응(Response)을 분리하여 기록한다.
4. **일반 프로그램 우선**:
   - 중복 제거, 메타데이터 조회, 스키마 검증, 통계 집계, 보고서 생성은 `11_AUTOMATION/`의 Python 스크립트로 실행한다.
5. **세션 종료 시 필수 기록**:
   - `00_CONTROL/현재연구상태.md`와 `00_CONTROL/변경기록.md`를 최신 상태로 갱신한다.
