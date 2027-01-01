from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db import Base, get_db
from app.documents.service import DocumentService
from app.api import document_service
from app.main import app


def test_document_api_upload_preview_rename_and_delete(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'api.db'}")
    Base.metadata.create_all(engine)
    settings = Settings(storage_dir=str(tmp_path / "storage"))

    def override_db() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    def override_service() -> DocumentService:
        return DocumentService(settings)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[document_service] = override_service
    try:
        client = TestClient(app)
        upload = client.post('/api/documents/upload', files={'files': ('notes.txt', 'Xin chào 日本語'.encode('utf-8'), 'text/plain')})
        assert upload.status_code == 200
        document = upload.json()[0]['document']
        assert document['processing_status'] == 'COMPLETED'
        listing = client.get('/api/documents')
        assert listing.status_code == 200
        assert listing.json()[0]['display_name'] == 'notes'
        content = client.get(f"/api/documents/{document['id']}/content")
        assert content.status_code == 200
        assert '日本語' in content.json()['blocks'][0]['content']
        renamed = client.patch(f"/api/documents/{document['id']}", json={'display_name': 'Renamed notes'})
        assert renamed.status_code == 200
        assert renamed.json()['display_name'] == 'Renamed notes'
        deleted = client.delete(f"/api/documents/{document['id']}")
        assert deleted.status_code == 204
        assert client.get(f"/api/documents/{document['id']}").status_code == 404
    finally:
        app.dependency_overrides.clear()
