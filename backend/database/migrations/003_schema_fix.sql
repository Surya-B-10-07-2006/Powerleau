-- Migration 003: Ensure all columns required by the application exist.
-- Run these statements in the Turso console in order.
-- These are all safe ADD COLUMN statements; they will fail if already present (safe to skip).

-- datasets table: core columns that may be missing from the original schema
ALTER TABLE datasets ADD COLUMN file_format TEXT DEFAULT '';
ALTER TABLE datasets ADD COLUMN file_size INTEGER DEFAULT 0;
ALTER TABLE datasets ADD COLUMN sha256 TEXT DEFAULT '';
ALTER TABLE datasets ADD COLUMN raw_path TEXT DEFAULT '';
ALTER TABLE datasets ADD COLUMN cleaned_path TEXT DEFAULT '';
ALTER TABLE datasets ADD COLUMN raw_rows INTEGER DEFAULT 0;
ALTER TABLE datasets ADD COLUMN raw_cols INTEGER DEFAULT 0;
ALTER TABLE datasets ADD COLUMN cleaned_rows INTEGER DEFAULT 0;
ALTER TABLE datasets ADD COLUMN cleaned_cols INTEGER DEFAULT 0;
ALTER TABLE datasets ADD COLUMN columns TEXT DEFAULT '[]';
ALTER TABLE datasets ADD COLUMN quality_score TEXT DEFAULT '{}';
ALTER TABLE datasets ADD COLUMN cleaning_lineage TEXT DEFAULT '[]';

-- analysis_runs table: all columns the code uses
ALTER TABLE analysis_runs ADD COLUMN dataset_name TEXT DEFAULT '';
ALTER TABLE analysis_runs ADD COLUMN stage TEXT DEFAULT 'queued';
ALTER TABLE analysis_runs ADD COLUMN progress_pct INTEGER DEFAULT 0;
ALTER TABLE analysis_runs ADD COLUMN current_message TEXT DEFAULT '';
ALTER TABLE analysis_runs ADD COLUMN error_message TEXT;
ALTER TABLE analysis_runs ADD COLUMN result TEXT;
ALTER TABLE analysis_runs ADD COLUMN updated_at TEXT DEFAULT '';

-- exports table: all columns the code uses
ALTER TABLE exports ADD COLUMN run_id TEXT DEFAULT '';
ALTER TABLE exports ADD COLUMN filename TEXT DEFAULT '';
ALTER TABLE exports ADD COLUMN format TEXT DEFAULT '';
ALTER TABLE exports ADD COLUMN size_bytes INTEGER DEFAULT 0;
ALTER TABLE exports ADD COLUMN expires_at TEXT DEFAULT '';

-- audit_logs table: all columns the code uses
ALTER TABLE audit_logs ADD COLUMN event_type TEXT DEFAULT '';
ALTER TABLE audit_logs ADD COLUMN details TEXT DEFAULT '{}';
