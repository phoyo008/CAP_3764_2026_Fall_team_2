"""Presentation page: the team deck, one slide at a time, next to the live demo.

Slides are markdown files in app/deck/ (one per presenter; format in app/deck_loader.py).
The slide number is kept in st.session_state and in the URL (?slide=3) so a refresh keeps our place.
Run from the repo root:  streamlit run app/streamlit_app.py  and pick "Presentation" in the sidebar.
"""
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parent
DECK_DIR = APP_DIR / "deck"
# Streamlit puts the main script's folder on sys.path, but not when this page is run on its own (tests).
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import deck_loader  # noqa: E402

ACCENT = "#1f4e79"  # the one accent colour: dark blue stays readable on a washed-out projector
DEMO_SECTION = deck_loader.SECTIONS[-1].label

st.set_page_config(page_title="Presentation: corporate financial risk", layout="wide")
SLIDE_BODY_KEY = "slide_body"
# Only to make bullets readable from the back of the room; no custom fonts or colours beyond the accent.
# A keyed container gets the CSS class st-key-<key>, so the bullets stay plain Markdown.
st.markdown(
    f"<style>.st-key-{SLIDE_BODY_KEY} li, .st-key-{SLIDE_BODY_KEY} p "
    "{font-size: 1.45rem; line-height: 1.6;}</style>",
    unsafe_allow_html=True,
)

slides, problems = deck_loader.load_deck(DECK_DIR)
for problem in problems:
    st.warning(problem)
if not slides:
    st.warning(f"No slides found in {DECK_DIR.relative_to(ROOT).as_posix()}/. Add a deck file to start.")
    st.stop()

n = len(slides)


def go_to(index: int):
    st.session_state.slide = min(max(index, 0), n - 1)


# A refresh starts a new session, so fall back to the URL; otherwise the session state wins.
if "slide" not in st.session_state:
    st.session_state.slide = deck_loader.index_from_param(st.query_params.get("slide"), n)
go_to(st.session_state.slide)
current = st.session_state.slide
st.query_params["slide"] = str(current + 1)
slide = slides[current]

# ---------- sidebar ----------
st.sidebar.header("Presentation")
for spec in deck_loader.SECTIONS:
    first = next((i for i, s in enumerate(slides) if s.section == spec.label), None)
    if first is None:
        continue
    st.sidebar.button(
        spec.label,
        key=f"section_{spec.filename}",
        on_click=go_to,
        args=(first,),
        type="primary" if slide.section == spec.label else "secondary",
        width="stretch",
    )
show_notes = st.sidebar.toggle("Show speaker notes", value=False)

# ---------- slide ----------
st.markdown(
    f"<p style='color:{ACCENT}; font-weight:600; margin-bottom:0'>{slide.section}</p>",
    unsafe_allow_html=True,
)
st.title(slide.title)

if slide.bullets:
    # Plain Markdown (no raw HTML wrapper), so the bullets render as a real list.
    with st.container(key=SLIDE_BODY_KEY):
        st.markdown(deck_loader.bullets_markdown(slide.bullets))

if slide.figure:
    path = deck_loader.resolve_figure(slide.figure, ROOT)
    if path is None or not path.is_file():
        st.warning(f"Figure not found: {slide.figure}. Run the notebook that saves it, or fix the path.")
    else:
        _, middle, _ = st.columns([1, 6, 1])
        middle.image(str(path), caption=slide.caption, width="stretch")

is_last_of_demo_section = slide.section == DEMO_SECTION and (
    current == n - 1 or slides[current + 1].section != DEMO_SECTION
)
if is_last_of_demo_section:
    st.divider()
    try:
        st.page_link("streamlit_app.py", label="Open the live demo", icon=":material/play_arrow:")
    except Exception:  # page registry missing, e.g. when this page runs on its own
        st.markdown("[Open the live demo](./)")

if show_notes:
    with st.container(border=True):
        st.caption("Speaker notes")
        st.markdown(slide.notes or "_No notes for this slide._")

# ---------- navigation ----------
st.write("")
prev_col, count_col, next_col = st.columns([1, 2, 1])
prev_col.button("Previous", key="previous", on_click=go_to, args=(current - 1,),
                disabled=current == 0, width="stretch")
count_col.caption(f"Slide {current + 1} of {n}")
next_col.button("Next", key="next", on_click=go_to, args=(current + 1,),
                disabled=current == n - 1, width="stretch")
