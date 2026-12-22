"""전국주차장정보표준데이터(.xls)를 raw.parking에 멱등 적재한다.

흐름 (docs/learning 설계 참고)
  ① 판단      파일 바이트 SHA-256 → ingest_logs 조회 → 적재/건너뜀 결정
  ② 기록 시작  [트랜잭션 A] ingest_logs INSERT status='running' RETURNING ingest_id
  ③ 적재+성공  [트랜잭션 B] raw.parking INSERT + ingest_logs UPDATE 'success'
  ④ 실패 처리  [트랜잭션 C] ③ 롤백 후 ingest_logs UPDATE 'failed'

실행 예:
  uv run python -m pdq_inspector.ingest.parking data/raw/파일.xls --stale-minutes N
"""

import argparse
import hashlib
import logging
import os
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
TARGET_TABLE = "raw.parking"
HEADER_ROW = 1  # pandas 기준 0부터 센 헤더 위치 (엑셀 1행은 빈 행, 2행이 헤더)

# 원본 헤더 → raw.parking 컬럼. 순서는 원본 파일과 003_raw_parking.sql과 같다.
COLUMN_MAP = [
    ("주차장관리번호", "parking_no"),
    ("주차장명", "parking_name"),
    ("주차장구분", "parking_category"),
    ("주차장유형", "parking_type"),
    ("소재지도로명주소", "road_address"),
    ("소재지지번주소", "jibun_address"),
    ("주차구획수", "space_count"),
    ("급지구분", "fee_grade"),
    ("부제시행구분", "rotation_rule"),
    ("운영요일", "operating_days"),
    ("평일운영시작시각", "weekday_open_time"),
    ("평일운영종료시각", "weekday_close_time"),
    ("토요일운영시작시각", "saturday_open_time"),
    ("토요일운영종료시각", "saturday_close_time"),
    ("공휴일운영시작시각", "holiday_open_time"),
    ("공휴일운영종료시각", "holiday_close_time"),
    ("요금정보", "fee_info"),
    ("주차기본시간", "basic_time"),
    ("주차기본요금", "basic_fee"),
    ("추가단위시간", "additional_unit_time"),
    ("추가단위요금", "additional_unit_fee"),
    ("1일주차권요금적용시간", "day_pass_applicable_time"),
    ("1일주차권요금", "day_pass_fee"),
    ("월정기권요금", "monthly_pass_fee"),
    ("결제방법", "payment_method"),
    ("특기사항", "special_notes"),
    ("관리기관명", "manager_org_name"),
    ("전화번호", "phone_number"),
    ("위도", "latitude"),
    ("경도", "longitude"),
    ("장애인전용주차구역보유여부", "disabled_zone_yn"),
    ("데이터기준일자", "data_reference_date"),
    ("제공기관코드", "provider_org_code"),
    ("제공기관명", "provider_org_name"),
]


def connect() -> psycopg.Connection:
    load_dotenv(PROJECT_ROOT / ".env")
    # autocommit=True: 트랜잭션은 아래에서 conn.transaction()으로 명시적으로만 연다.
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
    )


def sha256_of_file(path: Path) -> str:
    """파싱 전 파일 바이트 전체의 해시. 큰 파일도 메모리에 다 올리지 않게 1MB씩 읽는다."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def should_ingest(conn: psycopg.Connection, file_hash: str, stale_minutes: int) -> bool:
    """① 판단. 같은 해시의 이전 적재 기록으로 적재 여부를 정한다."""
    rows = conn.execute(
        """
        SELECT status,
               started_at > now() - make_interval(mins => %s) AS is_recent
        FROM raw.ingest_logs
        WHERE sha256_source_file = %s
        """,
        (stale_minutes, file_hash),
    ).fetchall()

    if not rows:
        return True
    if any(status == "success" for status, _ in rows):
        log.info("건너뜀: 같은 해시로 success 기록이 있음")
        return False
    if any(status == "running" and is_recent for status, is_recent in rows):
        log.info("건너뜀: 같은 해시로 %s분 이내 시작한 running 기록이 있음", stale_minutes)
        return False
    return True  # failed, 또는 오래된 running


def start_log(conn: psycopg.Connection, path: Path, file_hash: str) -> int:
    """② 기록 시작 [트랜잭션 A]. 블록을 나가는 순간 커밋되어 ③이 실패해도 남는다."""
    with conn.transaction():
        (ingest_id,) = conn.execute(
            """
            INSERT INTO raw.ingest_logs
                (source_file, target_table, sha256_source_file, status)
            VALUES (%s, %s, %s, 'running')
            RETURNING ingest_id
            """,
            (path.name, TARGET_TABLE, file_hash),
        ).fetchone()
    return ingest_id


def read_excel(path: Path) -> pd.DataFrame:
    df = pd.read_excel(
        path,
        header=HEADER_ROW,
        dtype=str,              # 식별자·코드의 앞자리 0, 표기 형식을 그대로 보존
        keep_default_na=False,  # "NA", "null" 같은 글자를 결측으로 바꾸지 않음
        na_values=[""],         # 진짜 빈 셀만 결측(→ NULL). 공백 " "은 문자열로 남김
    )

    expected = [ko for ko, _ in COLUMN_MAP]
    actual = list(df.columns)
    if actual != expected:
        # 스키마 불일치는 ERROR 등급: 적재를 멈추고 failed로 기록되게 예외를 던진다.
        raise ValueError(f"헤더 불일치. 기대={expected} 실제={actual}")
    return df


def load_rows(conn: psycopg.Connection, ingest_id: int, df: pd.DataFrame) -> int:
    """③ 적재 + 성공 기록 [트랜잭션 B]. 데이터와 success가 함께 커밋되거나 함께 롤백된다."""
    columns = ["ingest_id", "source_excel_row"] + [en for _, en in COLUMN_MAP]
    # 엑셀 행 번호 = pandas 인덱스 + (헤더 위치 + 1) + 1
    first_data_excel_row = HEADER_ROW + 2

    with conn.transaction():
        with conn.cursor() as cur:
            with cur.copy(f"COPY {TARGET_TABLE} ({', '.join(columns)}) FROM STDIN") as copy:
                for idx, values in zip(df.index, df.itertuples(index=False, name=None)):
                    row = [None if pd.isna(v) else v for v in values]  # NaN → NULL
                    copy.write_row([ingest_id, idx + first_data_excel_row, *row])

            cur.execute(
                """
                UPDATE raw.ingest_logs
                SET status = 'success', finished_at = now(), row_count = %s
                WHERE ingest_id = %s
                """,
                (len(df), ingest_id),
            )
    return len(df)


def mark_failed(conn: psycopg.Connection, ingest_id: int, error: Exception) -> None:
    """④ 실패 처리 [트랜잭션 C]. ③은 이미 롤백된 상태에서 새 트랜잭션으로 기록한다."""
    with conn.transaction():
        conn.execute(
            """
            UPDATE raw.ingest_logs
            SET status = 'failed', finished_at = now(), error_message = %s
            WHERE ingest_id = %s
            """,
            (f"{type(error).__name__}: {error}", ingest_id),
        )


def ingest(path: Path, stale_minutes: int) -> None:
    file_hash = sha256_of_file(path)
    log.info("파일 %s sha256=%s", path.name, file_hash)

    with connect() as conn:
        if not should_ingest(conn, file_hash, stale_minutes):
            return

        ingest_id = start_log(conn, path, file_hash)
        log.info("적재 시작 ingest_id=%s", ingest_id)

        try:
            df = read_excel(path)
            count = load_rows(conn, ingest_id, df)
        except Exception as e:
            mark_failed(conn, ingest_id, e)
            log.exception("적재 실패 ingest_id=%s", ingest_id)
            raise
        log.info("적재 성공 ingest_id=%s rows=%s", ingest_id, count)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="적재할 .xls 파일 경로")
    parser.add_argument(
        "--stale-minutes", type=int, required=True,
        help="이 시간(분)보다 오래된 running은 비정상 종료로 보고 다시 적재한다",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ingest(args.path.resolve(), args.stale_minutes)


if __name__ == "__main__":
    main()
