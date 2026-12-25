-- Student dropout warehouse (SQLite). One fact-style table plus code look-ups.
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_students_labelled;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS data_dictionary;
DROP TABLE IF EXISTS dim_marital_status;
DROP TABLE IF EXISTS dim_application_mode;
DROP TABLE IF EXISTS dim_course;
DROP TABLE IF EXISTS dim_nationality;
DROP TABLE IF EXISTS dim_qualification;
DROP TABLE IF EXISTS dim_occupation;

CREATE TABLE dim_marital_status   (code INTEGER PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE dim_application_mode (code INTEGER PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE dim_course           (code INTEGER PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE dim_nationality      (code INTEGER PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE dim_qualification    (code INTEGER PRIMARY KEY, label TEXT NOT NULL, level TEXT NOT NULL);
CREATE TABLE dim_occupation       (code INTEGER PRIMARY KEY, label TEXT NOT NULL, major_group TEXT NOT NULL);

CREATE TABLE students (
    student_id                  INTEGER PRIMARY KEY,
    marital_status              INTEGER NOT NULL REFERENCES dim_marital_status(code),
    application_mode            INTEGER NOT NULL REFERENCES dim_application_mode(code),
    application_order           INTEGER NOT NULL CHECK (application_order BETWEEN 0 AND 9),
    course                      INTEGER NOT NULL REFERENCES dim_course(code),
    daytime_attendance          INTEGER NOT NULL CHECK (daytime_attendance IN (0,1)),
    previous_qualification      INTEGER NOT NULL REFERENCES dim_qualification(code),
    previous_qualification_grade REAL   NOT NULL CHECK (previous_qualification_grade BETWEEN 0 AND 200),
    nationality                 INTEGER NOT NULL REFERENCES dim_nationality(code),
    mother_qualification        INTEGER REFERENCES dim_qualification(code),  -- NULL = unknown in source
    father_qualification        INTEGER REFERENCES dim_qualification(code),  -- NULL = unknown in source
    mother_occupation           INTEGER REFERENCES dim_occupation(code),     -- NULL = blank in source
    father_occupation           INTEGER REFERENCES dim_occupation(code),     -- NULL = blank in source
    admission_grade             REAL    NOT NULL CHECK (admission_grade BETWEEN 0 AND 200),
    displaced                   INTEGER NOT NULL CHECK (displaced IN (0,1)),
    special_needs               INTEGER NOT NULL CHECK (special_needs IN (0,1)),
    debtor                      INTEGER NOT NULL CHECK (debtor IN (0,1)),
    tuition_up_to_date          INTEGER NOT NULL CHECK (tuition_up_to_date IN (0,1)),
    gender_male                 INTEGER NOT NULL CHECK (gender_male IN (0,1)),
    scholarship_holder          INTEGER NOT NULL CHECK (scholarship_holder IN (0,1)),
    age_at_enrollment           INTEGER NOT NULL CHECK (age_at_enrollment BETWEEN 15 AND 100),
    international               INTEGER NOT NULL CHECK (international IN (0,1)),
    sem1_credited               INTEGER NOT NULL CHECK (sem1_credited >= 0),
    sem1_enrolled               INTEGER NOT NULL CHECK (sem1_enrolled >= 0),
    sem1_evaluations            INTEGER NOT NULL CHECK (sem1_evaluations >= 0),
    sem1_approved               INTEGER NOT NULL,
    sem1_grade                  REAL    NOT NULL CHECK (sem1_grade BETWEEN 0 AND 20),
    sem1_without_evaluations    INTEGER NOT NULL CHECK (sem1_without_evaluations >= 0),
    sem2_credited               INTEGER NOT NULL CHECK (sem2_credited >= 0),
    sem2_enrolled               INTEGER NOT NULL CHECK (sem2_enrolled >= 0),
    sem2_evaluations            INTEGER NOT NULL CHECK (sem2_evaluations >= 0),
    sem2_approved               INTEGER NOT NULL,
    sem2_grade                  REAL    NOT NULL CHECK (sem2_grade BETWEEN 0 AND 20),
    sem2_without_evaluations    INTEGER NOT NULL CHECK (sem2_without_evaluations >= 0),
    unemployment_rate           REAL    NOT NULL,
    inflation_rate              REAL    NOT NULL,
    gdp                         REAL    NOT NULL,
    no_academic_record          INTEGER NOT NULL CHECK (no_academic_record IN (0,1)),
    target                      TEXT    NOT NULL CHECK (target IN ('Dropout','Enrolled','Graduate')),
    CHECK (sem1_approved BETWEEN 0 AND sem1_enrolled),
    CHECK (sem2_approved BETWEEN 0 AND sem2_enrolled)
);
CREATE INDEX idx_students_course ON students(course);
CREATE INDEX idx_students_target ON students(target);

CREATE TABLE data_dictionary (
    column_name TEXT PRIMARY KEY, source_name TEXT, sql_type TEXT, role TEXT, feature_group TEXT,
    available_at TEXT, description TEXT, n_missing INTEGER, n_unique INTEGER, min_value TEXT, max_value TEXT
);

CREATE VIEW v_students_labelled AS
SELECT s.student_id, c.label AS course, m.label AS marital_status, a.label AS application_mode,
       n.label AS nationality, pq.level AS previous_qualification_level,
       COALESCE(mq.level,'Unknown') AS mother_qualification_level,
       COALESCE(fq.level,'Unknown') AS father_qualification_level,
       COALESCE(mo.major_group,'Unknown') AS mother_occupation_group,
       COALESCE(fo.major_group,'Unknown') AS father_occupation_group,
       s.age_at_enrollment, s.gender_male, s.scholarship_holder, s.debtor, s.tuition_up_to_date,
       s.admission_grade, s.sem1_enrolled, s.sem1_approved, s.sem1_grade,
       s.sem2_enrolled, s.sem2_approved, s.sem2_grade, s.no_academic_record, s.target
FROM students s
JOIN dim_course c            ON c.code = s.course
JOIN dim_marital_status m    ON m.code = s.marital_status
JOIN dim_application_mode a  ON a.code = s.application_mode
JOIN dim_nationality n       ON n.code = s.nationality
JOIN dim_qualification pq    ON pq.code = s.previous_qualification
LEFT JOIN dim_qualification mq ON mq.code = s.mother_qualification
LEFT JOIN dim_qualification fq ON fq.code = s.father_qualification
LEFT JOIN dim_occupation mo    ON mo.code = s.mother_occupation
LEFT JOIN dim_occupation fo    ON fo.code = s.father_occupation;
