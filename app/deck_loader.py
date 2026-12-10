"""Read the presentation slides from the markdown files in app/deck/.

No Streamlit here, so the parser can be tested on its own. File format, one file per section:

    # Slide title
    - up to four short bullets
    figure: reports/figures/<name>.png | optional caption
    notes:
    Speaker notes, any number of lines.
    ---
    # Next slide

Problems (missing file, slide without a title, too many bullets ...) are returned as readable
strings for the page to show with st.warning; the parser never raises on bad content.
"""
from dataclasses import dataclass
from pathlib import Path

SEPARATOR = "---"
MAX_BULLETS = 4


@dataclass(frozen=True)
class SectionSpec:
    label: str
    filename: str
    owner: str


# Order of the talk. Each presenter owns and commits their own file.
SECTIONS = [
    SectionSpec("Problem and data", "01_problem_data.md", "Helen"),
    SectionSpec("Technical results", "02_technical.md", "Jorlfran"),
    SectionSpec("Deployment and live demo", "03_deployment.md", "Lilly"),
]


@dataclass
class Slide:
    title: str
    bullets: list
    figure: str | None = None
    caption: str = ""
    notes: str = ""
    section: str = ""


def _default_caption(figure: str) -> str:
    return Path(figure).stem.replace("_", " ").capitalize()


def _parse_one(chunk: str, section: str, number: int):
    """Parse one slide's text; return (slide or None, problems)."""
    where = f"{section} slide {number}" if section else f"Slide {number}"
    problems, bullets, notes = [], [], []
    title, figure, caption, in_notes = None, None, "", False

    for raw in chunk.splitlines():
        line = raw.strip()
        if in_notes:
            notes.append(raw.rstrip())
        elif not line:
            continue
        elif line.startswith("# ") and title is None:
            title = line[2:].strip()
        elif line.startswith(("- ", "* ")):
            bullets.append(line[2:].strip())
        elif line.lower().startswith("figure:"):
            value = line.split(":", 1)[1].strip()
            path, _, label = value.partition("|")
            figure, caption = path.strip() or None, label.strip()
        elif line.lower().startswith("notes:"):
            in_notes = True
            rest = line.split(":", 1)[1].strip()
            if rest:
                notes.append(rest)
        else:
            problems.append(f"{where}: line ignored (not a title, bullet, figure or notes): '{line}'")

    if not title:
        problems.append(f"{where} has no '# Title' line, so it was skipped.")
        return None, problems
    if len(bullets) > MAX_BULLETS:
        problems.append(f"{where} ('{title}') has {len(bullets)} bullets; keep it to {MAX_BULLETS}.")
    if figure and not caption:
        caption = _default_caption(figure)
    slide = Slide(title, bullets, figure, caption, "\n".join(notes).strip(), section)
    return slide, problems


def parse_slides(text: str, section: str = ""):
    """Split a deck file on lines that are exactly '---'; return (slides, problems)."""
    chunks, current = [], []
    for line in text.splitlines():
        if line.strip() == SEPARATOR:
            chunks.append("\n".join(current))
            current = []
        else:
            current.append(line)
    chunks.append("\n".join(current))

    slides, problems = [], []
    for chunk in (c for c in chunks if c.strip()):
        slide, found = _parse_one(chunk, section, len(slides) + 1)
        problems.extend(found)
        if slide:
            slides.append(slide)
    return slides, problems


def load_deck_file(path: Path, section: str = ""):
    """Read and parse one deck file; a missing or unreadable file becomes a problem."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return [], [f"Could not read deck file {path.name} ({type(error).__name__})."]
    return parse_slides(text, section)


def load_deck(deck_dir: Path, sections=SECTIONS):
    """All slides in talk order, plus every problem found."""
    slides, problems = [], []
    for spec in sections:
        found, issues = load_deck_file(Path(deck_dir) / spec.filename, spec.label)
        slides.extend(found)
        problems.extend(issues)
    return slides, problems


def bullets_markdown(bullets) -> str:
    """The slide body as a plain Markdown list (no HTML), one '- ' line per bullet."""
    return "\n".join(f"- {bullet}" for bullet in bullets)


def resolve_figure(figure: str, root: Path):
    """Path of a figure relative to the repo root, or None if it points outside the repo."""
    root = Path(root).resolve()
    path = (root / figure).resolve()
    return path if path.is_relative_to(root) else None


def index_from_param(value, n_slides: int) -> int:
    """0-based slide index from the 1-based ?slide= query param, clamped to the deck."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return min(max(number, 1), max(n_slides, 1)) - 1
