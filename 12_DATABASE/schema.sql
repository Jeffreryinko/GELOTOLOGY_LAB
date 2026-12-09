-- GELOTOLOGY LAB Standard SQLite Schema v1.0
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS research_divisions (
    division_id TEXT PRIMARY KEY,
    name_ko TEXT NOT NULL,
    name_en TEXT NOT NULL,
    folder_name TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS research_fields (
    field_id TEXT PRIMARY KEY, -- G01..G30
    name_ko TEXT NOT NULL,
    name_en TEXT NOT NULL,
    division_id TEXT NOT NULL,
    definition TEXT,
    FOREIGN KEY (division_id) REFERENCES research_divisions(division_id)
);

CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY, -- SRC-0001
    title TEXT NOT NULL,
    authors TEXT NOT NULL,
    year INTEGER,
    venue TEXT,
    doi TEXT,
    url TEXT,
    source_type TEXT NOT NULL CHECK (source_type IN ('paper','book','historical','dictionary','dataset','video','observation','web')),
    access_scope TEXT NOT NULL CHECK (access_scope IN ('full_text_verified','abstract_only','secondary_citation','unverified')),
    citation_text TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sources_doi ON sources(doi) WHERE doi IS NOT NULL AND doi != '';

CREATE TABLE IF NOT EXISTS search_logs (
    log_id TEXT PRIMARY KEY,
    searched_at TEXT NOT NULL DEFAULT (datetime('now')),
    database_name TEXT NOT NULL,
    language TEXT NOT NULL,
    query TEXT NOT NULL,
    purpose TEXT NOT NULL,
    result_count INTEGER DEFAULT 0,
    selected_count INTEGER DEFAULT 0,
    excluded_count INTEGER DEFAULT 0,
    exclusion_reason TEXT,
    full_text_checked INTEGER DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS concepts (
    concept_id TEXT PRIMARY KEY, -- CON-001
    term_ko TEXT NOT NULL,
    term_en TEXT NOT NULL,
    lexical_def TEXT,
    etymology TEXT,
    philosophical_def TEXT,
    psychological_def TEXT,
    biological_def TEXT,
    sociological_def TEXT,
    linguistic_def TEXT,
    operational_def TEXT,
    existing_limits TEXT,
    candidate_def TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS actors (
    actor_id TEXT PRIMARY KEY, -- ACT-0001
    name TEXT NOT NULL,
    actor_type TEXT NOT NULL CHECK (actor_type IN ('human_creator','human_audience','animal_species','ai_system','hypothetical')),
    language_code TEXT,
    region TEXT,
    era_decade TEXT,
    species_scientific_name TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS works (
    work_id TEXT PRIMARY KEY, -- WRK-0001
    title TEXT NOT NULL,
    actor_id TEXT,
    year INTEGER,
    genre TEXT,
    medium TEXT,
    language_code TEXT,
    source_id TEXT,
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id),
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);

CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY, -- COR-A-001
    corpus_type TEXT NOT NULL CHECK (corpus_type IN ('A','B','C','D','E','F','G','H','I','J','K','L')),
    title TEXT NOT NULL,
    tier TEXT NOT NULL CHECK (tier IN ('T0','T1','T2','T3','T4')),
    record_nature TEXT NOT NULL CHECK (record_nature IN ('observed_real','historical_record','ai_generated','thought_experiment','direct_experiment')),
    summary TEXT NOT NULL,
    source_id TEXT,
    work_id TEXT,
    primary_division_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (source_id) REFERENCES sources(source_id),
    FOREIGN KEY (work_id) REFERENCES works(work_id),
    FOREIGN KEY (primary_division_id) REFERENCES research_divisions(division_id)
);

CREATE TABLE IF NOT EXISTS case_stimuli (
    stimulus_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    stimulus_type TEXT NOT NULL,
    raw_excerpt TEXT,
    language_code TEXT,
    medium TEXT,
    translation_notes TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS case_contexts (
    context_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    actor_id TEXT,
    recipient_desc TEXT,
    environment TEXT,
    social_relation TEXT,
    cultural_context TEXT,
    era TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE,
    FOREIGN KEY (actor_id) REFERENCES actors(actor_id)
);

CREATE TABLE IF NOT EXISTS case_responses (
    response_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    expression_observed TEXT,
    laughter_occurred TEXT CHECK (laughter_occurred IN ('yes','no','mixed','unverified','not_applicable')),
    felt_amusement TEXT CHECK (felt_amusement IN ('yes','no','mixed','unverified','not_applicable')),
    evidence_status TEXT CHECK (evidence_status IN ('observed','reported','inferred','unverified','not_applicable','disputed')),
    follow_up_behavior TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS uhn_analyses (
    analysis_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    uhn_version TEXT NOT NULL DEFAULT '1.0',
    axes_json TEXT NOT NULL, -- JSON object with U01..U18, each having {value, status}
    analyst TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS patterns (
    pattern_id TEXT PRIMARY KEY, -- PAT-001
    name_ko TEXT NOT NULL,
    name_en TEXT NOT NULL,
    layer TEXT NOT NULL CHECK (layer IN ('genre','material','medium','cognitive_mechanism','delivery','social_function','reaction')),
    definition TEXT NOT NULL,
    conditions_json TEXT
);

CREATE TABLE IF NOT EXISTS case_patterns (
    case_id TEXT NOT NULL,
    pattern_id TEXT NOT NULL,
    notes TEXT,
    PRIMARY KEY (case_id, pattern_id),
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE,
    FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id)
);

CREATE TABLE IF NOT EXISTS case_fields (
    case_id TEXT NOT NULL,
    field_id TEXT NOT NULL,
    PRIMARY KEY (case_id, field_id),
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES research_fields(field_id)
);

CREATE TABLE IF NOT EXISTS theories (
    theory_id TEXT PRIMARY KEY, -- THY-001
    name_ko TEXT NOT NULL,
    name_en TEXT NOT NULL,
    proponents TEXT NOT NULL,
    core_claim TEXT NOT NULL,
    known_limits TEXT,
    source_id TEXT,
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);

CREATE TABLE IF NOT EXISTS hypotheses (
    hypothesis_id TEXT PRIMARY KEY, -- HY-001
    title TEXT NOT NULL,
    statement TEXT NOT NULL,
    proposer TEXT NOT NULL,
    proposed_at TEXT NOT NULL,
    rationale TEXT NOT NULL,
    falsification_conditions TEXT NOT NULL,
    iv TEXT,
    dv TEXT,
    controls TEXT,
    measurement_method TEXT,
    status TEXT NOT NULL CHECK (status IN ('idea','literature_review','refined','design_complete','testing','partial_evidence','conflicting_evidence','falsified','revised','needs_replication','supported')),
    evidence_notes TEXT,
    counter_examples TEXT
);

CREATE TABLE IF NOT EXISTS counter_examples (
    counter_id TEXT PRIMARY KEY, -- CNT-001
    target_type TEXT NOT NULL CHECK (target_type IN ('theory','hypothesis','pattern')),
    target_id TEXT NOT NULL,
    case_id TEXT,
    description TEXT NOT NULL,
    source_id TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(case_id),
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY, -- EXP-001
    hypothesis_id TEXT,
    title TEXT NOT NULL,
    preregistration_path TEXT,
    status TEXT NOT NULL,
    design_summary TEXT,
    results_summary TEXT,
    FOREIGN KEY (hypothesis_id) REFERENCES hypotheses(hypothesis_id)
);

CREATE TABLE IF NOT EXISTS ideas (
    idea_id TEXT PRIMARY KEY,
    raw_text TEXT NOT NULL,
    registered_at TEXT NOT NULL DEFAULT (datetime('now')),
    core_question TEXT,
    division_id TEXT,
    status TEXT NOT NULL DEFAULT 'unreviewed',
    notes TEXT,
    FOREIGN KEY (division_id) REFERENCES research_divisions(division_id)
);

CREATE TABLE IF NOT EXISTS learning_records (
    record_id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    mastery_level INTEGER NOT NULL DEFAULT 0 CHECK (mastery_level BETWEEN 0 AND 7),
    last_reviewed_at TEXT,
    oral_exam_notes TEXT,
    FOREIGN KEY (concept_id) REFERENCES concepts(concept_id)
);

INSERT OR IGNORE INTO schema_migrations (version, description)
VALUES ('1.0.0', 'Initial Gelotology Lab V3.0 relational schema');
