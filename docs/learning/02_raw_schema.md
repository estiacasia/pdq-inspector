# 02. raw 스키마 설계

## 배운 개념 (내 말로)

### IF NOT EXISTS와 마이그레이션
- 테이블 이름의 유무를 기준으로 판단, 구조는 확인하지 않으므로 주의 필요
- 운영중인 테이블은 DROP 후 재생성하면 데이터가 사라지므로, 변경분만 담은 새파일을 담아 만들어 alter table로 적용한다.

## 이 프로젝트에서 내린 결정과 이유

### 원본을 전부 TEXT로 받는 이유
- 원천 데이터의 형태가 완벽하지 않더라도 유실 없이 안전하게 적재(Ingestion)하고, 변환(Transformation) 과정에서 발생하는 장애를 방지하기 위함 - 일부 형식은 조용한 변환, 일부형식은 적재 실패 등으로 진행됨

### 파일명과 적재시각을 ingest_logs에 둔 이유 (정규화, 갱신 이상)
- raw에 몰아서 두면 중복 저장되어 갱신이상 가능성 up

### ingest_logs를 raw에 둔 이유 (FK 의존 방향)
- RAW 파일과 의존관계가 있어 CLEAN에 두면 다른 계층에 의존하는 관계가 됨

### 상태값 3개와 강제 종료 시 running으로 남는 문제
- RUNNING, SUCCESS, FAILED / 일정 시간 지나도 RUNNING 상태인 행의 경우 비정상종료로 취급

### row_count가 실패 시 NULL인 이유
- 실패했을 경우 그 이후의 카운팅이 정상적으로 진행되지 않기 때문에 / 0은 카운팅을 실패했다는 의미가 아니라 수집된 갯수가 0개임을 의미

### 영문 컬럼명을 고른 근거
- pandas 등에서 한영 전환 불필요, 숫자로 시작하는 컬럼은 따옴표 필수인데 실수하기 쉬움

### sha256_source_file을 NOT NULL로 바로 추가한 이유 (004)
- 행이 0개인 상태라 NOT NULL로 바로 추가, 운영시였다면 NOT VALID 등으로 진행했을 것

## 실제 측정 결과

| 확인 | 결과 |
| --- | --- |
| `show server_encoding;` / `show client_encoding;` | 둘 다 `UTF8` |
| 주차장 파일 헤더 (`header=1`, `dtype=str`) | 34개, CLAUDE.md 목록과 순서 일치, 앞뒤 공백 없음 |
| `//` 주석이 들어간 DDL 실행 | `ERROR: syntax error at or near "//"` |
| `raw.ingest_logs` 컬럼 수 | 8 → 9 (`004` 적용 후) |
| `raw.parking` 컬럼 수 | 36 (관리용 2 + 원본 34) |
| 기존 행이 있을 때 `004` 실행 | `ERROR: column "sha256_source_file" ... contains null values` |
| `004`를 두 번 실행 | `ERROR: column "sha256_source_file" ... already exists` |

### PostgreSQL 날짜 변환 (`'값'::date`)

| 입력값 | 결과 |
| --- | --- |
| `2026-12-14` | `2026-12-14` |
| `20261214` | `2026-12-14` |
| `261214` | `2026-12-14` |
| `2026.12.14` | `2026-12-14` |
| `2026년12월14일` | `ERROR: invalid input syntax for type date` |

## 예상 면접 질문과 내 답변

> "DDL에 CREATE TABLE IF NOT EXISTS를 쓰셨네요. 나중에 raw.parking에 컬럼을 하나 추가해야 해서 이 파일에 한 줄을 넣고 다시 실행하면 어떻게 됩니까? 그리고 운영 중인 DB의 테이블 구조는 어떤 방식으로 바꿔야 합니까?"

- 컬럼 반영되지 않음 (기존 테이블 이름이 있으므로)
- 운영중인 테이블은 DROP 후 재생성하면 데이터가 사라지므로, 변경분만 담은 새파일을 담아 만들어 alter table로 적용한다.
