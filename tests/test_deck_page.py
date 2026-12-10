"""Tests for the presentation page: the slide parser and one render of the page."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

import deck_loader  # noqa: E402

PAGE_FILE = str(ROOT / "app" / "pages" / "1_Presentation.py")

TWO_SLIDES = """# First slide
- point one
- point two
figure: reports/figures/tuning_pr_auc.png | Tuning results
notes:
Say this first.
And this second.
---
# Second slide
- only point
"""


# ---------- parser ----------

def test_parser_splits_slides_and_reads_every_part():
    slides, problems = deck_loader.parse_slides(TWO_SLIDES, section="Technical")
    assert problems == []
    assert [s.title for s in slides] == ["First slide", "Second slide"]
    first, second = slides
    assert first.bullets == ["point one", "point two"]
    assert first.figure == "reports/figures/tuning_pr_auc.png"
    assert first.caption == "Tuning results"
    assert first.notes == "Say this first.\nAnd this second."
    assert first.section == "Technical"
    assert second.bullets == ["only point"]
    assert second.figure is None and second.notes == ""


def test_separator_must_be_alone_on_its_line():
    # "---" inside a bullet or a longer rule is not a slide break.
    text = "# One\n- a --- b\n----\n- c"
    slides, _ = deck_loader.parse_slides(text)
    assert len(slides) == 1
    assert slides[0].bullets == ["a --- b", "c"]


def test_figure_caption_defaults_to_the_file_name():
    slides, _ = deck_loader.parse_slides("# T\nfigure: reports/figures/leakage_rule_evidence.png")
    assert slides[0].caption == "Leakage rule evidence"


@pytest.mark.parametrize("text", ["", "   \n\n", "---\n---\n"])
def test_empty_file_gives_no_slides_and_no_problems(text):
    assert deck_loader.parse_slides(text) == ([], [])


def test_slide_without_title_is_skipped_with_a_readable_problem():
    slides, problems = deck_loader.parse_slides("- orphan bullet\n---\n# Good\n- ok", section="Demo")
    assert [s.title for s in slides] == ["Good"]
    assert len(problems) == 1 and "Demo" in problems[0] and "no '# Title'" in problems[0]


def test_too_many_bullets_and_unknown_lines_are_reported():
    text = "# Busy\n- 1\n- 2\n- 3\n- 4\n- 5\nstray text"
    slides, problems = deck_loader.parse_slides(text)
    assert len(slides[0].bullets) == 5  # content is kept, the author is told
    assert any("5 bullets" in p for p in problems)
    assert any("stray text" in p for p in problems)


def test_missing_deck_file_is_a_problem_not_an_exception(tmp_path):
    slides, problems = deck_loader.load_deck_file(tmp_path / "nope.md", section="Deployment")
    assert slides == []
    assert "nope.md" in problems[0]


def test_figure_path_resolves_inside_the_repo_only():
    assert deck_loader.resolve_figure("reports/figures/tuning_pr_auc.png", ROOT).exists()
    assert deck_loader.resolve_figure("../../outside.png", ROOT) is None


def test_slide_index_from_query_param_is_clamped():
    assert deck_loader.index_from_param("3", 14) == 2
    assert deck_loader.index_from_param("99", 14) == 13
    assert deck_loader.index_from_param("0", 14) == 0
    assert deck_loader.index_from_param("abc", 14) == 0
    assert deck_loader.index_from_param(None, 14) == 0


# ---------- the real deck files ----------

def test_real_deck_files_parse_cleanly_and_figures_exist():
    deck, problems = deck_loader.load_deck(ROOT / "app" / "deck")
    assert problems == []
    assert {s.section for s in deck} == {spec.label for spec in deck_loader.SECTIONS}
    for slide in deck:
        assert len(slide.bullets) <= deck_loader.MAX_BULLETS, slide.title
        if slide.figure:
            assert deck_loader.resolve_figure(slide.figure, ROOT).exists(), slide.figure


def test_technical_deck_never_calls_the_model_honest():
    text = (ROOT / "app" / "deck" / "02_technical.md").read_text(encoding="utf-8").lower()
    assert "honest model" not in text


# ---------- page ----------

def run_page(**query):
    pytest.importorskip("streamlit", reason="streamlit is not installed in this environment")
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(PAGE_FILE, default_timeout=30)
    for key, value in query.items():
        at.query_params[key] = value
    return at.run()


def test_page_renders_first_slide_without_exception():
    at = run_page()
    assert not at.exception
    assert any("Slide 1 of" in c.value for c in at.caption)


def test_slide_body_is_plain_markdown_list_inside_styled_container():
    at = run_page(slide="5")
    assert not at.exception
    slides, _ = deck_loader.load_deck(ROOT / "app" / "deck")
    expected = deck_loader.bullets_markdown(slides[4].bullets)

    # The bullets sit alone in the keyed container that the font-size CSS targets.
    containers = [b for b in at.main if type(b).__name__ == "Block" and b.proto.id.endswith("slide_body")]
    assert len(containers) == 1
    (body,) = containers[0].children.values()
    assert type(body).__name__ == "Markdown"
    assert body.value == expected
    assert not body.allow_html and "<" not in body.value
    assert len(body.value.splitlines()) == len(slides[4].bullets)
    assert all(line.startswith("- ") for line in body.value.splitlines())

    css = next(m.value for m in at.markdown if "<style>" in m.value)
    assert ".st-key-slide_body li" in css and "font-size: 1.45rem" in css


def test_next_button_and_query_param_move_the_slide():
    at = run_page(slide="3")
    assert not at.exception
    assert any("Slide 3 of" in c.value for c in at.caption)
    at.button(key="next").click().run()
    assert any("Slide 4 of" in c.value for c in at.caption)
    assert at.query_params["slide"] == "4"


def test_out_of_range_param_opens_last_slide_with_live_demo_link():
    at = run_page(slide="999")
    assert not at.exception
    caption = next(c.value for c in at.caption if "Slide" in c.value)
    number, total = caption.removeprefix("Slide ").split(" of ")
    assert number == total
    # Run on its own the page has no page registry, so the link falls back to plain markdown.
    assert any("Open the live demo" in m.value for m in at.markdown)
    assert at.button(key="next").disabled


def test_speaker_notes_are_hidden_until_toggled():
    at = run_page(slide="5")
    assert not any(c.value == "Speaker notes" for c in at.caption)
    at.sidebar.toggle[0].set_value(True).run()
    assert any(c.value == "Speaker notes" for c in at.caption)


def test_missing_figure_shows_warning_not_traceback(tmp_path, monkeypatch):
    deck = tmp_path / "deck"
    deck.mkdir()
    (deck / "02_technical.md").write_text("# Lost\nfigure: reports/figures/does_not_exist.png\n")
    # The page imports the same deck_loader module object, so point it at the broken deck.
    real_load_deck = deck_loader.load_deck
    monkeypatch.setattr(deck_loader, "load_deck", lambda _dir: real_load_deck(deck))
    at = run_page()
    assert not at.exception
    warnings = [w.value for w in at.warning]
    assert any("does_not_exist.png" in w for w in warnings)
    assert any("01_problem_data.md" in w for w in warnings)  # missing files are reported too
