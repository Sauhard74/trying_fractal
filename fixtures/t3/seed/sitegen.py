"""A tiny static site generator. Python standard library only.

Build:  python3 sitegen.py        (from the repository root)

Reads markdown pages from content/, renders them through templates/ with
string.Template, and writes the finished site to dist/ (one .html file per
page plus a generated index.html). dist/ is wiped and regenerated on every
build.
"""

import re
import shutil
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
TEMPLATE_DIR = ROOT / "templates"
DIST_DIR = ROOT / "dist"


def parse_frontmatter(text):
    """Split page source into (metadata dict, body).

    Frontmatter is the lines between two `---` marker lines at the very top
    of the file: `key: value` pairs, one per line. Only `title` is used by
    the build. A file without a leading --- block (or with one that is never
    closed) is treated as all body with empty metadata.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            meta = {}
            for line in lines[1:end]:
                key, sep, value = line.partition(":")
                if sep:
                    meta[key.strip()] = value.strip()
            return meta, "\n".join(lines[end + 1:])
    return {}, text


def render_inline(text):
    """Inline markdown: [text](url) links, nothing else."""
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)


def markdown_to_html(markdown):
    """Convert markdown to HTML. Deliberately minimal — the exact rules:

    - the text is split into blocks on blank lines
    - a single-line block of the form `# text` (1-6 '#'s, then a space)
      becomes <hN>text</hN>
    - every other block becomes <p>block</p> (newlines inside kept as-is)
    - links are rendered inline in both headings and paragraphs

    There is no emphasis, no lists, no code blocks, no images, and no HTML
    escaping — content is trusted.
    """
    html = []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        heading = re.fullmatch(r"(#{1,6}) (.+)", block)
        if heading:
            level = len(heading.group(1))
            html.append(f"<h{level}>{render_inline(heading.group(2))}</h{level}>")
        elif block.strip():
            html.append(f"<p>{render_inline(block)}</p>")
    return "\n".join(html)


def load_template(name):
    """Load a file from templates/ as a string.Template."""
    return Template((TEMPLATE_DIR / name).read_text(encoding="utf-8"))


def build():
    """Render every page in content/ plus the index into dist/."""
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    page_template = load_template("page.html")
    pages = []
    for path in sorted(CONTENT_DIR.glob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        page = {"slug": path.stem, "title": meta.get("title", path.stem)}
        page["html"] = page_template.substitute(
            title=page["title"], content=markdown_to_html(body)
        )
        (DIST_DIR / f"{page['slug']}.html").write_text(page["html"], encoding="utf-8")
        pages.append(page)

    items = "\n".join(
        f'<li><a href="{page["slug"]}.html">{page["title"]}</a></li>'
        for page in pages
    )
    index = load_template("index.html").substitute(items=items)
    (DIST_DIR / "index.html").write_text(index, encoding="utf-8")

    print(f"built {len(pages)} page(s) + index.html -> {DIST_DIR}")


if __name__ == "__main__":
    build()
