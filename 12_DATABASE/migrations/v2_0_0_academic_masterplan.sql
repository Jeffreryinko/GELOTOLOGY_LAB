-- GELOTOLOGY LAB v2.0.0 Academic Masterplan Migration
-- Preserves all V1/V2/V3/V4/V5 tables and rows; adds full 7-branch / 36-field /
-- 178-standard / 30-theory-candidate / 20-hypothesis-candidate / 10-experiment /
-- 180-chapter / 34-course / 30-day / 7-orthogonal-layer / alias-map architecture.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS major_branches (
    branch_id TEXT PRIMARY KEY,          -- I .. VII
    name_ko TEXT NOT NULL,
    linked_fields TEXT NOT NULL,
    role_description TEXT,
    governance_rule TEXT
);

CREATE TABLE IF NOT EXISTS id_alias_map (
    alias_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,           -- field, concept, theory, hypothesis, slot, experiment, chapter
    canonical_id TEXT NOT NULL,
    source_system TEXT NOT NULL,         -- masterplan_20261210, v1_v4_legacy
    notes TEXT,
    PRIMARY KEY (alias_id, entity_type)
);

CREATE TABLE IF NOT EXISTS research_standards (
    standard_id TEXT PRIMARY KEY,        -- STD-001 .. STD-178
    category TEXT NOT NULL,
    item_order INTEGER NOT NULL,
    item_name TEXT NOT NULL,
    specification TEXT
);

CREATE TABLE IF NOT EXISTS uhn_orthogonal_layers (
    layer_id TEXT PRIMARY KEY,           -- L1..L7, U01..U18, RULE-01..
    standard_type TEXT NOT NULL,         -- 7직교, UHN, 규칙
    axis_name TEXT NOT NULL,
    description TEXT,
    audit_rule TEXT
);

CREATE TABLE IF NOT EXISTS theory_candidates (
    candidate_id TEXT PRIMARY KEY,       -- TH-C01 .. TH-C30
    name TEXT NOT NULL,
    proponent_era TEXT,
    core_claim TEXT,
    explanatory_scope TEXT,
    competing_explanation TEXT,
    counterexample_focus TEXT,
    status TEXT NOT NULL DEFAULT 'CANDIDATE',
    mapped_theory_id TEXT REFERENCES theories(theory_id)
);

CREATE TABLE IF NOT EXISTS hypothesis_candidates (
    candidate_id TEXT PRIMARY KEY,       -- H01 .. H20
    branch_or_field TEXT,
    title TEXT NOT NULL,
    statement TEXT,
    iv_dv_summary TEXT,
    competing_theory TEXT,
    falsification_condition TEXT,
    data_or_experiment TEXT,
    status TEXT NOT NULL DEFAULT 'CANDIDATE',
    mapped_hypothesis_id TEXT REFERENCES hypotheses(hypothesis_id)
);

CREATE TABLE IF NOT EXISTS book_chapters_180 (
    chapter_id TEXT PRIMARY KEY,         -- V01-C01 .. V12-C15
    volume_num INTEGER NOT NULL,
    volume_title TEXT,
    chapter_num INTEGER NOT NULL,
    chapter_title TEXT NOT NULL,
    core_question TEXT,
    linked_fields TEXT,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    legacy_chapter_ref TEXT
);

CREATE TABLE IF NOT EXISTS graduate_courses_34 (
    course_id TEXT PRIMARY KEY,          -- COURSE-01 .. COURSE-34
    branch_or_track TEXT,
    title TEXT NOT NULL,
    core_topics TEXT,
    primary_readings TEXT,
    assessment_method TEXT,
    linked_fields TEXT
);

CREATE TABLE IF NOT EXISTS daily_curriculum_30 (
    day_id TEXT PRIMARY KEY,             -- DAY 01 .. DAY 30
    week_num TEXT,
    theme TEXT NOT NULL,
    retrieval_20m TEXT,
    theory_30m TEXT,
    cases_25m TEXT,
    critique_25m TEXT,
    oral_exam_20m TEXT,
    deliverable TEXT
);

CREATE TABLE IF NOT EXISTS case_candidates (
    candidate_id TEXT PRIMARY KEY,       -- CAND-001 .. CAND-019
    subject_name TEXT NOT NULL,
    work_or_source_target TEXT,
    phenomenon TEXT,
    comparative_mechanism TEXT,
    epistemic_note TEXT,
    priority_or_status TEXT,
    linked_actor_id TEXT REFERENCES actors(actor_id)
);

CREATE TABLE IF NOT EXISTS language_animal_history_targets (
    target_id TEXT PRIMARY KEY,          -- TARGET-001 .. TARGET-056
    domain_type TEXT NOT NULL,           -- 언어, 동물, 사료
    code_or_taxon TEXT,
    name TEXT NOT NULL,
    research_focus TEXT,
    primary_source_candidate TEXT,
    caution_or_limit TEXT,
    status TEXT NOT NULL DEFAULT 'CANDIDATE'
);

CREATE TABLE IF NOT EXISTS competency_levels (
    level_id TEXT PRIMARY KEY,           -- LEVEL0 .. LEVEL7, etc.
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    criteria TEXT,
    evidence_required TEXT
);
