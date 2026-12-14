# 온톨로지 기반 금융상품 질의응답 에이전트 — 팀 트리플에이치
> 자연어 질문을 국내 채권·국내/해외 ETF·공모펀드 마스터에 대한 SQL 조회로 옮겨 답하는 에이전트. 온톨로지와 지식 그래프가 조회 대상과 조건을 확정하고, 결정층 가드가 그 조건을 SQL에 강제해 **환각 없이 근거와 함께** 답한다.

| 기간 | 형태 | 팀 | 내 역할 | 수상 |
|---|---|---|---|---|
| 2026.08–09 | 미래에셋 AI Festival (금융상품 Agent 과제) | 트리플에이치 · 3명 | 팀장 · 펀드 데이터 전처리, 온톨로지 구축 | — |

## 문제
"AA- 이상 회사채 중 만기 3년 이내", "삼성전자를 담은 해외 ETF"처럼 조건이 얽힌 금융상품 질문에 LLM이 바로 답하면
**없는 상품을 지어내거나 조건을 슬쩍 완화한다.** 금융 답변에서는 치명적이다.
답은 반드시 데이터 조회 결과여야 하고, 조회할 수 없는 질문은 "확인할 수 없다"고 말해야 한다.

## 결과
- 평가 규격(단일 질의 → 5필드 JSON: `retrieved_context` · `think_trace` · `answer` …)을 지키는 **HTTPS 평가 API**를 대회 기간 동안 운영 — 규격은 [docs/API_SPEC.md](docs/API_SPEC.md)
- 국내채권 · 국내 ETF · 해외 ETF · 공모펀드 **4개 상품군 + 외부 수집 편입종목**을 하나의 지식 그래프로 연결해 교차질의 지원
- **회귀 테스트 1,610건** — 오답이 나올 때마다 규칙·가드·테스트를 함께 추가하는 방식으로 규칙 묶음을 다듬음
- 기술 제안서: [docs/기술제안서/](docs/기술제안서/)

## 접근 방법
```
질문 → 의도 분석(HCX) → 온톨로지 탐색 · SQL 추출 → 답변 생성 → 5필드 JSON
                          ├ 규칙 필터: 상품군 판정 · 부재 선언 · 값 표준표 · 기준일 · 되묻기
                          └ KG 접지 → 근거문서 → SQL 계획(HCX) → 확정식 · 가드 → 검사 → 실행
```
- **선언만으로 판정되는 질문은 SQL을 만들지 않는다**: 없는 속성·없는 등급·기준일 밖·다의어는 온톨로지 선언으로 즉답
- **숫자는 LLM이 쓰지 않는다**: 개수·분포·랭킹·목록은 조회 결과를 코드가 그대로 옮긴다
- **조건을 완화하지 않는다**: 조회 결과가 0행이면 조건을 풀어 다시 찾지 않고 "확인할 수 없음"으로 답한다
- 사람의 판단(규칙·예외)은 `ontology/enums/*.yaml`, 기계적 사실(개체·별칭·계층)은 데이터에서 자동 생성 — 둘을 분리해 데이터가 바뀌어도 규칙이 유지되게 했다

## 기술 스택
Python 3.12 · FastAPI · SQLite · HyperCLOVA X (HCX-005) · RDF/OWL(Turtle) · Docker Compose · Caddy

## 폴더 구조
```
├── src/
│   ├── runtime/         라우팅 · KG 접지 · 게이트 · 결정층 가드 · 답변 조립
│   ├── hcx/             HyperCLOVA X 연동 — 의도 분석 · SQL 계획 · 답변 작성
│   └── api/             FastAPI 서버 (/answer · /health)
├── ontology/
│   ├── enums/           도메인별 규칙 yaml — 조건식·모수·되묻기·부재 선언의 단일 원천
│   └── shared/          개체·별칭·계층 선언 (수동분)
├── scripts/             데이터 수집 · DB 빌드 · 온톨로지 빌드 · 제안서 빌드
├── eval/                평가 문항(.jsonl)과 실행기
├── tests/               회귀 테스트
├── deploy/              Caddy 설정 · 배포 스크립트
└── docs/                API 규격 · 기술 제안서 · 설계/분석 기록
```

## 실행 방법
```bash
cp .env.example .env                       # HYPERCLOVA_API_KEY 등
python scripts/build_db.py                 # 주최 제공 엑셀 → 마스터 4테이블
python scripts/load_external_holdings.py   # 외부 수집분 → ext_* 테이블
python scripts/build_ontology.py           # yaml → KG 테이블 + ontology/*.ttl 생성
docker compose up -d --build               # Caddy(80/443) → api(8000)
pytest -q                                  # DB가 필요한 항목은 없으면 자동 skip
```

## 데이터 & 라이선스
- 주최 측 제공 데이터(`1.금융상품/`)와 이를 가공한 DB, **데이터에서 자동 생성되는 온톨로지 파일(`ontology/*.ttl`, `ontology/shared/*_auto.yaml`)은 대회 데이터 이용 조건에 따라 포함하지 않는다.** 커밋 이력에서도 제거했다. 데이터를 받으면 위 빌드 스크립트로 그대로 재생성된다.
- 외부 수집 데이터의 출처·수집일·라이선스는 `data/external/holdings/SOURCES.md`에 정리했다.
- 주최 측이 제시한 예시 문항(`eval/questions_official_sample.jsonl`)도 포함하지 않는다.
- 노트북은 출력을 비운 상태로 둔다.
