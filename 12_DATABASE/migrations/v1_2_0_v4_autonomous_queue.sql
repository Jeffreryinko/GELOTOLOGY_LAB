-- Migration v1.2.0: GELOTOLOGY LAB V4.0 Autonomous Task Queue, 15 Projects (P01-P15), and 650-Slot Creator Master Framework
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS research_tasks (
    task_id TEXT PRIMARY KEY, -- TSK-001
    division_id TEXT,
    title TEXT NOT NULL,
    purpose TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 5, -- 1 (highest) to 10
    required_sources TEXT,
    model_level TEXT NOT NULL CHECK (model_level IN ('LEVEL_0','LEVEL_1','LEVEL_2','LEVEL_3','LEVEL_4')),
    depends_on TEXT,
    completion_criteria TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','RUNNING','VALIDATING','COMPLETED','BLOCKED','DEFERRED')),
    output_files TEXT,
    findings_summary TEXT,
    failure_reason TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    next_task_id TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (division_id) REFERENCES research_divisions(division_id)
);

CREATE TABLE IF NOT EXISTS research_projects (
    project_id TEXT PRIMARY KEY, -- P01..P15
    title TEXT NOT NULL,
    objective TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    linked_hypotheses TEXT,
    linked_cases TEXT,
    open_questions TEXT
);

CREATE TABLE IF NOT EXISTS creator_slots (
    slot_id TEXT PRIMARY KEY, -- SLOT-KO-1930-01
    language_code TEXT NOT NULL,
    language_name TEXT NOT NULL,
    decade TEXT NOT NULL, -- 1900s..2020s
    slot_num INTEGER NOT NULL CHECK (slot_num BETWEEN 1 AND 5),
    actor_id TEXT,
    creator_role TEXT,
    status TEXT NOT NULL DEFAULT 'EMPTY' CHECK (status IN ('EMPTY','CANDIDATE','IN_PROGRESS','ANALYZED')),
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id)
);

INSERT OR IGNORE INTO schema_migrations (version, description)
VALUES ('1.2.0', 'V4.0 autonomous research_tasks queue, P01-P15 research_projects, and 650-slot creator_slots');
