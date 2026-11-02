-- Only prospective rate bindings change. Issued grants and all holds/history stay intact.
ALTER TABLE control.credit_rate_bindings
    ADD COLUMN start_window_ms bigint NOT NULL DEFAULT 30000
    CHECK (start_window_ms BETWEEN 30000 AND 600000);
