# 공개 실험 데이터 접근 보고: 래트 50 kHz 발성 연구 (Figshare)

- **URL**: `https://figshare.com/s/ab8f75ecfdeaea5153b0`
- **접근 시도 결과**: Python `urllib.request` 조회 시 **`HTTP 202 Accepted` (본문 길이 0 bytes)** 반환 — Figshare 웹 프론트엔드 비공개 공유 링크의 JS/WAF 게이트로 인해 자동화 스크립트에서 원자료 파일 목록 및 다운로드가 차단됨.
- **대조 결과**: 유인원 장난 연구(`https://doi.org/10.6084/m9.figshare.c.7043065`)는 Figshare Public REST API v2(`collections/7043065`)를 통해 정상 접근되어 `rspb20232345_si_003.xlsx` (142행 × 67열) 원자료를 확보 및 재현 완료함.
- **조치**: 접근 제한 우회를 시도하지 않으며, 래트 원자료는 `접근 보류(HTTP 202 JS-gated)`로 기록함.
