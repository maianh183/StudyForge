import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, inspect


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
    from app.models import GenerationJob
    from app.db import Base
    Base.metadata.create_all(engine)
    result = run_migration(database_url)
    assert result.returncode == 0, result.stderr
    assert 'generation_jobs' in inspect(engine).get_table_names()
    assert 'alembic_version' in inspect(engine).get_table_names()
