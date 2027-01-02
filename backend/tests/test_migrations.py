import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy import text


BACKEND = Path(__file__).resolve().parents[1]


def run_migration(database_url: str, revision: str = 'head') -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment['DATABASE_URL'] = database_url
    environment['PYTHONPATH'] = str(BACKEND)
    return subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', revision], cwd=BACKEND, env=environment, text=True, capture_output=True, check=False)


def test_initial_migration_creates_schema(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'fresh.db'}"
    result = run_migration(database_url)
    assert result.returncode == 0, result.stderr
    engine = create_engine(database_url)
    assert 'generation_jobs' in inspect(engine).get_table_names()
    assert 'alembic_version' in inspect(engine).get_table_names()


def test_initial_migration_preserves_existing_foundation_table(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'existing.db'}"
    engine = create_engine(database_url)
    from app.db import Base
    Base.metadata.create_all(engine)
    result = run_migration(database_url)
    assert result.returncode == 0, result.stderr
    assert 'generation_jobs' in inspect(engine).get_table_names()
    assert 'alembic_version' in inspect(engine).get_table_names()


def test_quiz_upgrade_preserves_document_and_generation_records(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'upgrade.db'}"
    assert run_migration(database_url, '0002_documents').returncode == 0
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO generation_jobs (id, task_category, status, attempts, created_at, updated_at) VALUES ('job-1', 'DOCUMENT_ANALYSIS', 'PENDING', 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"))
        connection.execute(text("INSERT INTO documents (id, original_filename, display_name, file_type, file_size, file_hash, processing_status, created_at, updated_at) VALUES ('doc-1', 'notes.txt', 'notes', 'TXT', 5, 'hash-1', 'COMPLETED', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"))
    assert run_migration(database_url, 'head').returncode == 0
    tables = inspect(engine).get_table_names()
    assert {'questions', 'quiz_sessions', 'assessment_results'} <= set(tables)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT id FROM generation_jobs WHERE id='job-1'")).scalar_one() == 'job-1'
        assert connection.execute(text("SELECT id FROM documents WHERE id='doc-1'")).scalar_one() == 'doc-1'
