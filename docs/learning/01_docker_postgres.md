# 01. Docker로 PostgreSQL 실행 환경 구성

## 배운 개념 (내 말로)

### 이미지, 컨테이너, 볼륨의 차이
- 이미지 : 설치 정보 담긴 파일 / 컨테이너 : 설치된 파일이 돌아가는 공간 / 볼륨 : 데이터 저장

### down과 down -v의 차이
- down은 컨테이너 쓰기 계층의 데이터가 삭제되고, down -v 는 볼륨 측 데이터(실제 유효데이터)가 날아감

### 헬스체크
- docker 컨테이너가 떠있는 것과 접속 가능한 것은 다름, 접속가능할지 알기 위해서

## 이 프로젝트에서 내린 결정과 이유

### 버전 고정, 127.0.0.1 바인딩, .env 분리
- 버전 고정은 latest 등으로 설정하면 버전 일관성 유지 X / 버전 다르면 기존 볼륨으로 기동 불가능성 존재
- 127.0.0.1 바인딩은 이 pc안에서만 접속가능하게 / 생략하면 0.0.0.0으로 열려 다른 기기도 접근 가능.
- key값이나 비밀번호나 민감정보는 .env 파일에 저장시키고 gitignore에 포함시켜 정보유출 차단

### TZ 설정
- 시간대 통일(미설정시 utc-0)

### 백업 전략
- 논리백업(pg_dump) 진행 / 기존 물리 백업은 데이터 정합성에 문제 생길 수 있음 (db가 계속 돌아가는 중이라)

## 실제 측정 결과

| 확인 | 명령 | 결과 |
| --- | --- | --- |
| PostgreSQL 버전 | `select version();` | `PostgreSQL 17.12 (Debian 17.12-1.pgdg13+1)` |
| 컨테이너 상태 | `docker compose ps` | `Up (healthy)` |
| 포트 바인딩 | `docker compose ps` | `127.0.0.1:5432->5432/tcp` |
| `.env` 커밋 차단 | `git status` | `.env`가 목록에 나오지 않음 |
| 시간대 | `show timezone;` | `Asia/Seoul` |
| 현재 시각 | `select now();` | `2026-12-17 14:48:18.500776+09` |
| 인코딩 | `show server_encoding;` / `show client_encoding;` | 둘 다 `UTF8` |

### 장애 기록 (4주차 runbook 후보)

| 날짜 | 증상 | 원인 | 조치 |
| --- | --- | --- | --- |
| 2026-12-17 | `docker` 명령이 `dockerDesktopLinuxEngine` pipe 연결 실패 | Docker 엔진 미실행 | Docker Desktop 실행 |
| 2026-12-17 | 엔진 시작 실패 `wsl-data.tar does not exist` | 설치 파일 누락 (원인 미확정) | 덮어쓰기 설치는 "up to date"로 건너뜀 → 제거 후 재설치. 볼륨 재생성됨 |
| 2026-12-17 | 재설치 후 `docker: command not found` | 터미널이 설치 전 PATH를 갖고 있음 | 터미널 재시작 |
| 2026-12-21 | `raw` 스키마와 테이블이 사라짐 | Docker Desktop 재설치로 볼륨 삭제 (볼륨 생성 시각 10:30 KST) | DDL `001`~`004` 재적용. 교훈: 재설치 전 `pg_dump` 먼저 |

## 예상 면접 질문과 내 답변

> "Docker로 띄운 DB에서 docker compose down을 하면 데이터가 날아가나요? 실수로 데이터를 지우는 명령은 무엇이고, 운영에서는 그 위험을 어떻게 막겠습니까?"

- compose down은 컨테이너만 지우고, down -v 는 볼륨까지 지워서 데이터가 사라짐. 일관된 논리 백업을 만듬으로서 위험을 막음
