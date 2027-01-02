from io import BytesIO

import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api import document_service
from app.core.config import Settings
from app.db import Base, get_db
from app.documents.service import DocumentService
from app.main import app
from test_pdf_tables import vocabulary_pdf

V = "/api/vocabulary"
C = V + "/collections"
Q = "/api/quiz"
ROWS = [["単語", "Cách đọc", "Nghĩa tiếng Việt"], ["学校", "がっこう", "Trường học"], ["猫", "", "Cat"]]


@pytest.fixture()
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def database():
        with Session(engine, autoflush=False) as db:
            yield db

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[document_service] = lambda: DocumentService(
        Settings(storage_dir=str(tmp_path / "docs"))
    )
    try:
        with TestClient(app) as c:
            c.engine = engine
            yield c
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def fixture_bytes(ext):
    buf = BytesIO()
    if ext == "pdf":
        return vocabulary_pdf()
    if ext == "xlsx":
        book = Workbook()
        for row in ROWS:
            book.active.append(row)
        book.save(buf)
    elif ext == "docx":
        doc = Document()
        table = doc.add_table(rows=3, cols=3)
        for i, row in enumerate(ROWS):
            for j, value in enumerate(row):
                table.cell(i, j).text = value
        doc.save(buf)
    else:
        return "\n".join(",".join(r) for r in ROWS).encode()
    return buf.getvalue()


def post(client, path, data=None):
    response = client.post(path, json=data)
    assert response.status_code == 200, response.text
    return response.json()


def import_table(client, ext):
    response = client.post("/api/documents/upload", files={"files": ("words." + ext, fixture_bytes(ext))})
    doc = response.json()[0]["document"]
    table = client.get(f"{V}/documents/{doc['id']}/tables").json()["tables"][0]
    mapping = dict(document_id=doc["id"], table_id=table["id"], header=0)
    result = post(client, V + "/preview", mapping)
    assert result["columns"] == {"word": 0, "readings": 1, "meanings": 2}
    assert "Missing readings" in result["rows"][1]["issues"]
    entries = {str(r["index"]): r["entry"] for r in result["rows"]}
    entries["2"]["readings"] = ["ねこ"]
    item = post(client, V + "/import", dict(collection={"name": "Review"}, mapping=mapping, entries=entries))
    return C + "/" + item["id"]


@pytest.mark.parametrize("ext", ["xlsx", "docx", "csv", "pdf"])
def test_document_import(client, ext):
    path = import_table(client, ext)
    client.engine.dispose()
    rows = client.get(path).json()["entries"]
    assert rows[0]["meanings"] == ["Trường học"]
    assert rows[1]["readings"] == ["ねこ"] and rows[1]["source"]["original"][1] == ""
    if ext == "pdf":
        assert rows[0]["source"]["reference"]["page_number"] == 1
    assert client.get(C + "?search=Review").json()[0]["count"] == 2
    assert client.get(path + "?search=ねこ").json()["entries"] == [rows[1]]


def test_paste_headerless_selection_and_management(client):
    doc = post(
        client,
        "/api/documents/paste",
        dict(display_name="Rows", text="猫\tcat|kitty\tA\n猫\tcat|kitty\tA\nx\t\tB"),
    )["document"]
    mapping = dict(document_id=doc["id"], table_id="text", columns={"word": 0, "meanings": 1, "group": 2})
    preview = post(client, V + "/preview", mapping)
    assert "Exact duplicate row" in preview["rows"][0]["issues"]
    assert client.post(V + "/preview", json={**mapping, "columns": {"word": 0, "meanings": 0}}).status_code == 422
    entry = preview["rows"][0]["entry"]
    assert entry["meanings"] == ["cat", "kitty"]
    path = (
        C
        + "/"
        + post(client, V + "/import", dict(mapping=mapping, entries={"0": entry}, collection={"name": "Test"}))[
            "id"
        ]
    )
    detail = client.get(path + "?group=A").json()
    assert detail["count"] == 1
    key = path + "/entries/" + detail["entries"][0]["id"]
    assert client.put(key, json={**entry, "word": "ねこ"}).json()["source"]["original"][0] == "猫"
    assert client.delete(key).is_success
    assert client.put(path, json={"name": "New"}).json()["name"] == "New"
    assert client.delete(path).is_success
    assert client.get(path).status_code == 404
