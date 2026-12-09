# GELOTOLOGY LAB

글로벌 웃음학 연구소 (Global Gelotology Research Institute) — V1.0 + V3.0 통합 운영 공간

## 핵심 목적
인간과 비인간 생명체의 웃음, 유머, 해학, 재미, 유희, 장난, 놀이, 희극을 사례 중심으로 수집·분석하고, 자연과학·사회과학·인문학·공학·예술을 아우르는 검증 가능한 통합 학문 체계로 발전시킨다.

동시에 연구소장(사용자)이 단순 관리자가 아니라 세계적인 웃음학 연구자로 성장할 수 있도록 일일 학습, 구술시험, 가설 등록 및 반론 훈련을 병행한다.

## 디렉토리 구조
- `00_CONTROL/`: 연구 헌장, 로드맵, 현재 상태, 모델 정책, 품질 기준, 변경 기록
- `01_IDEA_LAB/`: 사용자 아이디어 원문 보존 및 연구 후보 관리
- `02_SOURCE_LIBRARY/`: 논문, 학술서, 역사 사료, 사전, 출처 메타데이터 (원본과 가공 분리)
- `03_CORPUS/`: 12개 유형별 실제 사례 코퍼스 (A~L)
- `04_RESEARCH_DIVISIONS/`: 12대 연구본부 (공통 코퍼스에 대한 다학문 분석 관점)
- `05_UHN_STANDARD/`: UHN 18개 축 표준 스키마, 코드북, 평가자 매뉴얼
- `06_HYPOTHESES/`: 기존 이론, 신규 가설(HY-ID), 검증 중/지지/반증 가설
- `07_RESEARCH_PROJECTS/`: 세부 연구 프로젝트 (P01~P15)
- `08_EXPERIMENTS/`: 실험 계획, 사전등록, 원본 데이터, 분석 결과
- `09_PERSONAL_ACADEMY/`: 연구소장 일일 교재, 학습 노트, 구술시험, 직접 실습
- `10_PUBLICATIONS/`: 5대 장기 출판물 초안 및 학술 논문 후보
- `11_AUTOMATION/`: Python 기반 문헌 검색, 중복 제거, 스키마 검증, 보고서 자동화
- `12_DATABASE/`: `gelotology.sqlite` (표준 SQLite 데이터베이스)
- `13_DASHBOARD/`: 최소 기능 웹 연구 대시보드 (FastAPI + 반응형 UI)

## 빠른 시작
```bash
# 스키마 검증 및 DB 상태 확인
python3 11_AUTOMATION/validate_schema.py

# 대시보드 실행 (기본 포트 8765)
python3 13_DASHBOARD/server.py
```
