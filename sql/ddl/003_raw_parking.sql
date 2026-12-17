CREATE TABLE IF NOT EXISTS raw.parking (
    ingest_id                 BIGINT  NOT NULL
                              REFERENCES raw.ingest_logs (ingest_id),
    source_excel_row          INTEGER NOT NULL, -- 실제 엑셀 파일의 행 번호

    -- 원본 컬럼 34개: 전부 TEXT, 제약 없음. 주석은 원본 헤더명
    parking_no                TEXT,  -- 주차장관리번호
    parking_name              TEXT,  -- 주차장명
    parking_category          TEXT,  -- 주차장구분
    parking_type              TEXT,  -- 주차장유형
    road_address              TEXT,  -- 소재지도로명주소
    jibun_address             TEXT,  -- 소재지지번주소
    space_count               TEXT,  -- 주차구획수
    fee_grade                 TEXT,  -- 급지구분
    rotation_rule             TEXT,  -- 부제시행구분
    operating_days            TEXT,  -- 운영요일
    weekday_open_time         TEXT,  -- 평일운영시작시각
    weekday_close_time        TEXT,  -- 평일운영종료시각
    saturday_open_time        TEXT,  -- 토요일운영시작시각
    saturday_close_time       TEXT,  -- 토요일운영종료시각
    holiday_open_time         TEXT,  -- 공휴일운영시작시각
    holiday_close_time        TEXT,  -- 공휴일운영종료시각
    fee_info                  TEXT,  -- 요금정보
    basic_time                TEXT,  -- 주차기본시간
    basic_fee                 TEXT,  -- 주차기본요금
    additional_unit_time      TEXT,  -- 추가단위시간
    additional_unit_fee       TEXT,  -- 추가단위요금
    day_pass_applicable_time  TEXT,  -- 1일주차권요금적용시간
    day_pass_fee              TEXT,  -- 1일주차권요금
    monthly_pass_fee          TEXT,  -- 월정기권요금
    payment_method            TEXT,  -- 결제방법
    special_notes             TEXT,  -- 특기사항
    manager_org_name          TEXT,  -- 관리기관명
    phone_number              TEXT,  -- 전화번호
    latitude                  TEXT,  -- 위도
    longitude                 TEXT,  -- 경도
    disabled_zone_yn          TEXT,  -- 장애인전용주차구역보유여부
    data_reference_date       TEXT,  -- 데이터기준일자
    provider_org_code         TEXT,  -- 제공기관코드
    provider_org_name         TEXT   -- 제공기관명
);
