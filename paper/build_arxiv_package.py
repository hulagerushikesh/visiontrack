"""Prepare the gate paper's upload for arXiv, in a clean folder.

arXiv builds the PDF itself and publishes the source files, comments included.
This script makes the copy that may be published:

- working comments are removed from the LaTeX source;
- the figures sit next to the source, under plain relative names;
- nothing else is included (no PDF, log, notes or unused figure).

It stops if a working note, a non-ASCII character or a missing figure would go
out, or if the abstract is longer than arXiv accepts. It uploads nothing.

Run from the repository root:

    python paper/build_arxiv_package.py            # writes reports/arxiv/
    python paper/build_arxiv_package.py --out DIR

In the output folder, `upload/` holds the files for arXiv, `gate-paper-arxiv.zip`
the same files in one archive, and `form.txt` the text for arXiv's web form.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

if __package__:
    from paper.check_gate_paper_numbers import strip_comments
else:
    from check_gate_paper_numbers import strip_comments

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper" / "visiontrack-gate.tex"
FIGURES = ROOT / "docs" / "figures"
ABSTRACT_LIMIT = 1920  # characters, https://info.arxiv.org/help/prep.html
MARKERS = ("VERIFY", "UPDATE", "TODO", "FIXME", r"\today")


def upload_source(tex: str) -> str:
    """Return the source as it may be published."""
    out = strip_comments(tex)
    out = re.sub(r"\\graphicspath\{.*\}\n", "", out)
    # The references are written in the file itself, so no style is looked up.
    out = re.sub(r"\\bibliographystyle\{[^}]*\}\n", "", out)
    return out


def figures(tex: str) -> list[str]:
    return re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]*)\}", tex)


def plain(tex: str) -> str:
    """Turn simple LaTeX into the plain text that arXiv's form accepts."""
    out = tex.replace(r"\%", "%").replace(r"\\", " ").replace("~", " ")
    return re.sub(r"\s+", " ", out).strip()


def form_text(tex: str) -> dict[str, str]:
    title = re.search(r"\\title\{(.*?)\}\n", tex, re.S)
    author = re.search(r"\\IEEEauthorblockN\{(.*?)\}", tex)
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S)
    if not (title and author and abstract):
        raise SystemExit("title, author or abstract not found")
    return {
        "Title": plain(title[1]),
        "Authors": plain(author[1]),
        "Abstract": plain(abstract[1]),
        "Figures": str(len(re.findall(r"\\begin\{figure\*?\}", tex))),
        "Tables": str(len(re.findall(r"\\begin\{table\*?\}", tex))),
    }


def problems(source: str, form: dict[str, str]) -> list[str]:
    """List everything that must be fixed before the files may go out."""
    out = [f"working marker left in the source: {m}" for m in MARKERS if m in source]
    if re.search(r"(?<!\\)%", source):
        out.append("a comment is left in the source")
    strange = sorted({c for c in source if ord(c) > 126 or (ord(c) < 32 and c not in "\n\t")})
    if strange:
        out.append(f"non-ASCII characters in the source: {strange}")
    for name in ("Title", "Authors", "Abstract"):
        if "\\" in form[name] or "$" in form[name]:
            out.append(f"LaTeX left in the {name.lower()} for the form")
    if len(form["Abstract"]) > ABSTRACT_LIMIT:
        out.append(f"abstract has {len(form['Abstract'])} characters, limit {ABSTRACT_LIMIT}")
    for name in figures(source):
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:png|jpg|pdf)", name):
            out.append(f"figure name is not a plain file name: {name}")
        elif not (FIGURES / name).is_file():
            out.append(f"figure not found: {name}")
    return out


def build(out: Path) -> list[str]:
    tex = PAPER.read_text()
    source = upload_source(tex)
    form = form_text(source)
    wrong = problems(source, form)
    if wrong:
        raise SystemExit("Not ready:\n- " + "\n- ".join(wrong))

    upload = out / "upload"
    if upload.exists():
        shutil.rmtree(upload)
    upload.mkdir(parents=True)
    (upload / PAPER.name).write_text(source)
    for name in figures(source):
        shutil.copyfile(FIGURES / name, upload / name)

    names = sorted(p.name for p in upload.iterdir())
    with zipfile.ZipFile(out / "gate-paper-arxiv.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(upload / name, name)

    (out / "form.txt").write_text(
        f"Title\n{form['Title']}\n\n"
        f"Authors\n{form['Authors']}\n\n"
        f"Abstract ({len(form['Abstract'])} of {ABSTRACT_LIMIT} characters)\n{form['Abstract']}\n\n"
        f"Comments (fill in the page count from the final PDF)\n"
        f"__ pages, {form['Figures']} figures, {form['Tables']} tables. "
        "Code and results: https://github.com/hulagerushikesh/visiontrack\n\n"
        "Primary category\ncs.CV\n"
    )
    return names


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "reports" / "arxiv")
    out = parser.parse_args().out
    names = build(out)
    print(f"{out}: {', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
