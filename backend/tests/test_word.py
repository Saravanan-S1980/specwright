"""Session 38: the PRD as a Word file, and the small Markdown converter behind it. No model, no network."""

import pytest
from docx import Document

from app import word
from app.agents.citation_checker import CitationReport
from app.prds import PrdStore
from app.stages.prd import render_markdown
from tests.test_prd import make_prd


@pytest.fixture(autouse=True)
def exports_in_a_temp_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(word, "data_dir", lambda: tmp_path / "data")
    return tmp_path / "data"


def paragraphs(document, style=None):
    return [p.text for p in document.paragraphs if style is None or p.style.name == style]


# ---- the converter -------------------------------------------------------------------------

def test_headings_bullets_numbers_bold_and_italic_come_through():
    document = Document()
    word.add_markdown(document, "# Title\n\n## Goals\n\n- **Fast.** A *quick* reminder [T-1]\n- Second\n\n1. First step\n2. Second step\n\nPlain text.\n")
    assert paragraphs(document, "Heading 1") == ["Title"] and paragraphs(document, "Heading 2") == ["Goals"]
    bullets = [p for p in document.paragraphs if p.style.name == "List Bullet"]
    assert bullets[0].text == "Fast. A quick reminder [T-1]"
    assert [(r.text, r.bold, r.italic) for r in bullets[0].runs] == [("Fast.", True, None), (" A ", None, None), ("quick", None, True), (" reminder [T-1]", None, None)]
    assert "1. First step" in paragraphs(document) and "Plain text." in paragraphs(document)


def test_numbers_are_text_so_a_second_list_starts_at_one_again():
    document = Document()
    word.add_markdown(document, "1. a\n2. b\n\n1. c\n")
    assert [p.text for p in document.paragraphs if p.text[0].isdigit()] == ["1. a", "2. b", "1. c"]


def test_a_mermaid_diagram_becomes_a_list_of_steps_because_word_cannot_draw_it():
    flow = ("```mermaid\nflowchart TD\n"
            '    begin(["Booking is made"])\n    soon{"Visit within 24 hours?"}\n    now["Send now"]\n'
            '    begin --> soon\n    soon -->|"yes"| now\n```\n')
    document = Document()
    word.add_markdown(document, "## Flow\n\n" + flow)
    assert [p.text for p in document.paragraphs if p.style.name == "List Bullet"] == ["Booking is made \u2192 Visit within 24 hours?", "Visit within 24 hours? \u2192 Send now (yes)"]
    assert not any("flowchart" in p.text or "```" in p.text for p in document.paragraphs)


def test_a_code_block_that_is_not_a_diagram_is_kept_as_plain_text():
    document = Document()
    word.add_markdown(document, "```\nsome code\n```\n")
    assert paragraphs(document) == ["some code"]


def test_the_title_can_be_left_to_the_caller():
    document = Document()
    word.add_markdown(document, "# Title\n\n## Part\n\n### Sub\n", skip_title=True)
    assert paragraphs(document, "Heading 1") == ["Part"] and paragraphs(document, "Heading 2") == ["Sub"]  # "Title" is left out, the rest move up one level


# ---- the PRD file --------------------------------------------------------------------------

@pytest.fixture
def saved_prd():
    return PrdStore().save("demo", make_prd(), [], CitationReport(), ["FT-1"])


def test_the_prd_file_holds_every_section_the_markdown_has(saved_prd, exports_in_a_temp_folder):
    path = word.write_prd_docx(saved_prd, "Demo project", "demo")
    assert path == exports_in_a_temp_folder / "exports" / "demo" / "prd-v1.docx"
    document = Document(str(path))
    markdown_sections = [l[3:] for l in saved_prd.markdown.splitlines() if l.startswith("## ")]
    assert paragraphs(document, "Heading 1")[:len(markdown_sections)] == markdown_sections  # the "##" sections, under the Title
    text = "\n".join(paragraphs(document))
    assert "Patients get reminders after their visit. [T-1]" in text  # a sentence keeps its evidence IDs
    assert "Project: Demo project. Version 1, not accepted yet." in text
    assert document.paragraphs[0].text.startswith("Product requirements document, version 1")
    assert paragraphs(document, "Title") == ["Product requirements document, version 1"]


def test_an_accepted_prd_says_who_accepted_it(saved_prd):
    accepted = saved_prd.model_copy(update={"accepted_at": saved_prd.created_at, "accepted_by": "asha"})
    document = Document(str(word.write_prd_docx(accepted, "Demo project", "demo")))
    assert "accepted by asha" in "\n".join(paragraphs(document))


def test_exporting_again_never_replaces_the_first_file(saved_prd):
    first, second = word.write_prd_docx(saved_prd, "Demo", "demo"), word.write_prd_docx(saved_prd, "Demo", "demo")
    assert (first.name, second.name) == ("prd-v1.docx", "prd-v1-2.docx") and first.exists() and second.exists()


def test_the_prd_file_is_stamped_as_a_prd_so_import_refuses_it_as_a_spec(saved_prd):
    path = word.write_prd_docx(saved_prd, "Demo", "demo")
    assert word.read_stamp(Document(str(path))) == {"kind": "prd", "project_id": "demo", "version": 1}


def test_a_project_id_cannot_leave_the_exports_folder(exports_in_a_temp_folder):
    for sneaky in ("../../etc", "/etc", "a/b", "..", "."):
        folder = word.exports_folder(sneaky)
        assert folder.parent == exports_in_a_temp_folder / "exports" and "/" not in folder.name and folder.name not in ("", ".", "..")


def test_the_markdown_is_unchanged_by_the_export(saved_prd):
    assert saved_prd.markdown == render_markdown(saved_prd.prd, title="Product requirements document, version 1")
