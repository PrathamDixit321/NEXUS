from openpyxl import Workbook
from pptx import Presentation

from app.services.document_service import extract_text


def test_extract_text_from_xlsx_includes_sheet_and_cell_content(tmp_path) -> None:
    path = tmp_path / "quarterly-plan.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Budget"
    worksheet.append(["Quarter", "Revenue"])
    worksheet.append(["Q1", 120000])
    workbook.save(path)

    pages = extract_text(path, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    assert pages == [(1, "Worksheet: Budget\nQuarter | Revenue\nQ1 | 120000")]


def test_extract_text_from_pptx_includes_slide_content(tmp_path) -> None:
    path = tmp_path / "roadmap.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Product roadmap"
    slide.placeholders[1].text = "Launch the knowledge workspace"
    presentation.save(path)

    pages = extract_text(path, "application/vnd.openxmlformats-officedocument.presentationml.presentation")

    assert any("Product roadmap" in content for _, content in pages)
    assert any("Launch the knowledge workspace" in content for _, content in pages)
