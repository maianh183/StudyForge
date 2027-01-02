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


def test_vocabulary_upgrade_keeps_populated_quiz_history(tmp_path):
    url = f"sqlite:///{tmp_path/'phase3.db'}"
    assert run_migration(url, "0004_quiz_acceptance").returncode == 0
    engine = create_engine(url)
    with engine.begin() as db:
        db.execute(text("""INSERT INTO quizzes (id,title,question_count,randomize_questions,randomize_options,
            feedback_policy,scoring_policy,created_at) VALUES ('q','Old',1,0,0,'AFTER_SUBMISSION','{}',CURRENT_TIMESTAMP)"""))
        db.execute(text("""INSERT INTO quiz_sessions (id,quiz_id,mode,state,feedback_policy,started_at)
            VALUES ('s','q','ASSESSMENT','COMPLETED','AFTER_SUBMISSION',CURRENT_TIMESTAMP)"""))
        db.execute(text("""INSERT INTO assessment_results (id,session_id,earned_points,max_points,percentage,
            correct_count,incorrect_count,unanswered_count,pending_count,is_final,created_at)
            VALUES ('r','s',1,1,100,1,0,0,0,1,CURRENT_TIMESTAMP)"""))
    result = run_migration(url)
    assert result.returncode == 0, result.stderr
    assert {"vocabulary_collections","vocabulary_entries","vocabulary_questions","vocabulary_quizzes"} <= set(inspect(engine).get_table_names())
    with engine.connect() as db:
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0008_reviews"
        assert db.execute(text("""SELECT q.archived,r.percentage FROM quizzes q JOIN quiz_sessions s
            ON s.quiz_id=q.id JOIN assessment_results r ON r.session_id=s.id""")).one() == (0,100)
        assert not db.execute(text("PRAGMA foreign_key_check")).all()

def test_phase5_preserves_phase4_learning_records(tmp_path):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session
    from app.main import app
    from app.db import get_db
    from app.api import document_service
    from app.documents.service import DocumentService
    from app.core.config import Settings
    from test_vocabulary import import_table,start,answer,post,Q
    url=f"sqlite:///{tmp_path/'phase4.db'}"
    assert run_migration(url,"0005_vocabulary").returncode==0
    engine=create_engine(url)
    def isolated():
        with Session(engine,autoflush=False) as db:
            yield db
    app.dependency_overrides[get_db]=isolated
    app.dependency_overrides[document_service]=lambda:DocumentService(Settings(storage_dir=str(tmp_path/"uploads")))
    try:
        with engine.begin() as db:
            db.execute(text("INSERT INTO generation_jobs (id,task_category,status,attempts,created_at,updated_at) VALUES ('legacy','DOCUMENT_ANALYSIS','COMPLETED',1,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        with TestClient(app) as client:
            path=import_table(client,"xlsx")
            s=start(client,path)
            answer(client,s,0,"がっこう")
            session=Q+"/sessions/"+s["id"]
            result=post(client,session+"/submit")
            stats=client.get(path+"/mastery").json()
            assert stats and result["correct_count"]==1
        def snapshot():
            with engine.connect() as db:
                return {key:db.execute(text(f"SELECT * FROM {key} ORDER BY id")).all() for key in ("documents","document_content_blocks","vocabulary_collections","vocabulary_entries","quizzes","quiz_session_questions","assessment_results","question_assessment_results")}
        before=snapshot()
        assert all(before.values())
        result_migration=run_migration(url)
        assert result_migration.returncode==0,result_migration.stderr
        assert snapshot()==before
        with TestClient(app) as client:
            assert client.get(path+"/mastery").json()==stats
            assert client.get(session+"/results").json()==result
            assert client.get("/api/ai/jobs").json()[0]["id"]=="legacy"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
