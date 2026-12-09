-- Migration v1.1.0: Academic Audit & Evidence Granularity Upgrade
PRAGMA foreign_keys = ON;

ALTER TABLE sources ADD COLUMN source_status TEXT NOT NULL DEFAULT 'DISCOVERED'
    CHECK (source_status IN (
        'DISCOVERED','METADATA_VERIFIED','ABSTRACT_REVIEWED','FULLTEXT_ACQUIRED',
        'FULLTEXT_ANALYZED','EVIDENCE_EXTRACTED','CROSS_VALIDATED','HUMAN_REVIEWED'
    ));
ALTER TABLE sources ADD COLUMN license TEXT;
ALTER TABLE sources ADD COLUMN verified_date TEXT;
ALTER TABLE sources ADD COLUMN abstract_text TEXT;
ALTER TABLE sources ADD COLUMN fulltext_path TEXT;
ALTER TABLE sources ADD COLUMN access_notes TEXT;

ALTER TABLE cases ADD COLUMN epistemic_type TEXT NOT NULL DEFAULT 'G'
    CHECK (epistemic_type IN ('A','B','C','D','E','F','G','H'));
ALTER TABLE cases ADD COLUMN traceable_locator TEXT;

ALTER TABLE counter_examples ADD COLUMN classification TEXT NOT NULL DEFAULT 'unverified'
    CHECK (classification IN ('true_falsification','boundary_case','scope_mismatch','unverified'));
ALTER TABLE counter_examples ADD COLUMN audit_notes TEXT;

CREATE TABLE IF NOT EXISTS audit_history (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL, -- 'hypothesis', 'counter_example', 'source', 'case'
    entity_id TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    reason TEXT NOT NULL,
    audited_at TEXT NOT NULL DEFAULT (datetime('now'))
);

INSERT OR IGNORE INTO schema_migrations (version, description)
VALUES ('1.1.0', 'Add 8-stage source_status, case epistemic_type A-H, traceable_locator, and audit_history');
