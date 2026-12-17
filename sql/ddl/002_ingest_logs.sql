CREATE TABLE IF NOT EXISTS raw.ingest_logs (
    ingest_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file    TEXT        NOT NULL,
    target_table   TEXT        NOT NULL,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    status         TEXT        NOT NULL
                   CHECK (status IN ('running', 'success', 'failed')), -- 진행중, 성공, 실패
    row_count      INTEGER, -- NULL 이면 적재가 끝나지 않아 건수를 모름
    error_message  TEXT
);
