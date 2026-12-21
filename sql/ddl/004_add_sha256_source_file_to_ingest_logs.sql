ALTER TABLE raw.ingest_logs
    ADD COLUMN sha256_source_file TEXT NOT NULL; -- 행이 0개라 NOT NULL 바로 추가
    -- 운영중이였으면 NULL 허용으로 추가 → 기존 행에 해시를 채움(UPDATE) → SET NOT NULL
    -- 또는 NOT VALID 방식으로 진행했을 것
