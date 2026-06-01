CREATE TABLE IF NOT EXISTS universities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT NOT NULL,
    city TEXT,
    state_region TEXT,
    lat REAL,
    lon REAL,
    type TEXT CHECK(type IN ('national','liberal_arts','specialized','institute')),
    size INTEGER,
    international_pct REAL,
    climate TEXT,
    website TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS admission_overall (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    gpa_avg REAL,
    gpa_25_75 TEXT,
    sat_25_75 TEXT,
    act_25_75 TEXT,
    ielts_min REAL,
    toefl_min INTEGER,
    duolingo_min INTEGER,
    acceptance_rate REAL,
    international_accept_rate REAL,
    yield_rate REAL,
    test_policy TEXT,
    early_accept_rate REAL,
    rd_accept_rate REAL,
    class_profile_notes TEXT
);

CREATE TABLE IF NOT EXISTS admission_courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    curriculum_type TEXT NOT NULL,
    subject_area TEXT NOT NULL,
    required_years REAL DEFAULT 0,
    recommended_years REAL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS admission_by_program (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    program_name TEXT NOT NULL,
    program_category TEXT NOT NULL,
    alevel_offer TEXT,
    ib_offer TEXT,
    ib_hl_requirements TEXT,
    ap_requirements TEXT,
    sat_recommendation TEXT,
    act_recommendation TEXT,
    prerequisites TEXT,
    competitiveness INTEGER CHECK(competitiveness BETWEEN 1 AND 5),
    admissions_test TEXT,
    interview_required INTEGER DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS rankings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    source TEXT NOT NULL,
    rank INTEGER,
    subject TEXT,
    year INTEGER DEFAULT 2026
);

CREATE TABLE IF NOT EXISTS costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    tuition_year REAL,
    living_expenses_year REAL,
    currency TEXT DEFAULT 'USD',
    scholarship_available INTEGER DEFAULT 0,
    need_blind INTEGER DEFAULT 0,
    need_blind_international INTEGER DEFAULT 0,
    aid_policy_notes TEXT
);

CREATE TABLE IF NOT EXISTS application_info (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    university_id INTEGER NOT NULL REFERENCES universities(id),
    application_system TEXT,
    early_deadline TEXT,
    rd_deadline TEXT,
    essay_count INTEGER DEFAULT 1,
    interview_required INTEGER DEFAULT 0,
    supplemental_requirements TEXT,
    application_fee INTEGER
);

CREATE INDEX IF NOT EXISTS idx_universities_country ON universities(country);
CREATE INDEX IF NOT EXISTS idx_admission_univ ON admission_overall(university_id);
CREATE INDEX IF NOT EXISTS idx_courses_univ ON admission_courses(university_id);
CREATE INDEX IF NOT EXISTS idx_program_univ ON admission_by_program(university_id);
CREATE INDEX IF NOT EXISTS idx_program_category ON admission_by_program(program_category);
CREATE INDEX IF NOT EXISTS idx_rankings_univ ON rankings(university_id);
CREATE INDEX IF NOT EXISTS idx_rankings_source ON rankings(source);
CREATE INDEX IF NOT EXISTS idx_costs_univ ON costs(university_id);
