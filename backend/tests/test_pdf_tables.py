import pymupdf as pdf
import pytest
from app.documents.parsers.pdf_parser import PdfParser


def vocabulary_pdf(layout="grid"):
    with pdf.open() as doc:
        for _ in range(2):
            page = doc.new_page()
            page.insert_text((40, 35), "Vocabulary list")
            if layout == "grid":
                for x in [40, 200, 360, 520]:
                    page.draw_line((x, 50), (x, 170))
                for y in [50, 90, 130, 170]:
                    page.draw_line((40, y), (520, y))
            for i, value in enumerate(["Word", "Reading", "Meaning"]):
                page.insert_text((50+160*i, 75), value)
            page.insert_text((50, 115), "学校", fontname="japan")
            page.insert_text((210, 115), "がっこう", fontname="japan")
            page.insert_htmlbox((370, 95, 510, 125), "Trường học")
            page.insert_text((50, 155), "猫", fontname="japan")
            page.insert_text((370 if layout != "ambiguous" else 153, 155), "Cat")
            page.insert_text((40, 210), "End of list")
        return doc.tobytes()


@pytest.mark.parametrize("layout", ["grid", "borderless", "ambiguous"])
def test_pdf_layouts(tmp_path, layout):
    path = tmp_path / "vocab.pdf"
    path.write_bytes(vocabulary_pdf(layout))
    parsed = PdfParser().parse(path, document_id="synthetic")
    tables = [b for b in parsed.blocks if b.block_type == "TABLE"]
    text = " ".join(b.content or "" for b in parsed.blocks)
    assert "Vocabulary list" in text and "End of list" in text
    if layout != "grid":
        assert not tables and parsed.warnings and "学校" in text
        return
    assert "学校" not in text
    assert [t.source_reference.reference_data["page_number"] for t in tables] == [1, 2]
    for table in tables:
        assert len(table.source_reference.reference_data["bbox"]) == 4
        assert table.payload["headers"] == ["Word", "Reading", "Meaning"]
        assert table.payload["rows"] == [["学校", "がっこう", "Trường học"], ["猫", "", "Cat"]]
        assert len(table.payload["cells"][2][1]) == 4
