"""The gate paper's numbers match the records, and its arXiv files are clean."""

from __future__ import annotations

import zipfile

import pytest

from paper import build_arxiv_package as package
from paper import check_gate_paper_numbers as numbers

TEX = numbers.PAPER.read_text()


def test_every_number_in_the_paper_has_a_record():
    missing, loose, total = numbers.check(TEX)
    assert missing == []
    assert loose == []
    assert total > 400


@pytest.mark.parametrize(
    ("right", "wrong"),
    [
        ("23 to 4 and 169 to 112", "23 to 5 and 169 to 112"),  # one digit
        ("gating caused 192 additional", "gating caused 129 additional"),  # digits swapped
        ("HOTA from 47.78 to 47.97", "HOTA from 47.97 to 47.78"),  # order swapped
    ],
)
def test_a_wrong_number_is_noticed(right, wrong):
    assert TEX.count(right) == 1
    missing, loose, _ = numbers.check(TEX.replace(right, wrong))
    assert missing or loose


def test_a_number_without_a_record_is_noticed():
    changed = TEX.replace(r"\section{Conclusion}", r"\section{Conclusion} We saw 4,321 vehicles.")
    missing, loose, _ = numbers.check(changed)
    assert missing == []
    assert len(loose) == 1 and "4,321" in loose[0]


def test_comments_go_and_percent_signs_stay():
    tex = "a 95\\% range % private note\n% whole line\nnext\n"
    assert numbers.strip_comments(tex) == "a 95\\% range\nnext\n"


def test_upload_holds_only_the_source_and_its_figures(tmp_path):
    names = package.build(tmp_path)
    source = (tmp_path / "upload" / "visiontrack-gate.tex").read_text()
    assert sorted(names) == sorted(["visiontrack-gate.tex", *package.figures(source)])
    assert zipfile.ZipFile(tmp_path / "gate-paper-arxiv.zip").namelist() == names
    assert "../" not in source
    assert "Fourteenth draft" not in source
    # The AI statement must survive the clean-up, and stands only in the Acknowledgment.
    before, acknowledgment = source.split(r"\section*{Acknowledgment}")
    assert "Claude" in acknowledgment
    assert "Claude" not in before and "AI coding" not in before


def test_unfinished_files_are_refused():
    source = package.upload_source(TEX)
    form = package.form_text(source)
    assert package.problems(source, form) == []
    assert package.problems(source + "VERIFY this", form)
    assert package.problems(source + "na\u00efve", form)
    assert package.problems(source + "x % note", form)
    assert package.problems(source, form | {"Abstract": "a" * (package.ABSTRACT_LIMIT + 1)})
    assert package.problems(source + r"\includegraphics{../docs/private.png}", form)
