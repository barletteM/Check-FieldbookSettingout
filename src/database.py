"""Local comparison-history database; source content is never persisted by default."""
from __future__ import annotations
import json, sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parents[1] / "outputs" / "history.sqlite"

def _connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS comparisons (id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        project_info TEXT, survey_filename TEXT, design_filename TEXT, settings TEXT, statistics TEXT, report_filename TEXT)""")
    return conn

def save_history(project_info, survey_filename, design_filename, settings, statistics, report_filename):
    with _connect() as conn: conn.execute("INSERT INTO comparisons(project_info,survey_filename,design_filename,settings,statistics,report_filename) VALUES (?,?,?,?,?,?)", (json.dumps(project_info),survey_filename,design_filename,json.dumps(settings),json.dumps(statistics),report_filename))

def history():
    with _connect() as conn:
        return conn.execute("SELECT id, created_at, project_info, survey_filename, design_filename, report_filename FROM comparisons ORDER BY id DESC").fetchall()
