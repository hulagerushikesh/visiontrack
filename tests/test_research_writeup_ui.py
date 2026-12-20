"""Observable contracts for the React research article migration."""

from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_writeup_keeps_research_claims_and_evidence() -> None:
    page = (ROOT / "src/features/research-writeup/ResearchWriteup.tsx").read_text()
    for claim in (
        "163 (−13%)",
        "217 → 202, p&lt;0.05",
        "DanceTrack HOTA −0.043, +29 ID switches",
        "HOTA −0.205",
        "ID switches 40 → 400+",
        "1.4e-3",
    ):
        assert claim in page
    assert "/assets/appearance_mot17_stratified.png" in page
    assert "/assets/kalman_calibration.png" in page


def test_writeup_has_reading_navigation_and_direct_anchors() -> None:
    page = (ROOT / "src/features/research-writeup/ResearchWriteup.tsx").read_text()
    for section_id in ("setup", "appearance", "motion", "uncertainty", "takeaway"):
        assert f'["{section_id}",' in page
    assert "IntersectionObserver" in page
    assert "ReadingProgress" in page
    assert 'aria-label="Article sections"' in page
    assert "scroll-mt-28" in page


def test_writeup_uses_shared_shell_and_updates_document_metadata() -> None:
    app = (ROOT / "src/App.tsx").read_text()
    page = (ROOT / "src/features/research-writeup/ResearchWriteup.tsx").read_text()
    assert "path==='/writeup'?<ResearchWriteup/>" in app
    assert "document.title" in page
    assert 'link[rel="canonical"]' in page
    assert "https://visiontrack.hulage.in/writeup" in page


def test_writeup_reports_the_svmot_traffic_result_with_its_limits() -> None:
    import json
    import re

    page = (ROOT / "src/features/research-writeup/ResearchWriteup.tsx").read_text()
    assert '["traffic",' in page
    result = json.loads((ROOT / "experiments/svmot_gate_v1_result.json").read_text())
    seqs = list(result["sequences"].values())
    labels = {
        "gate_on": "Gate on (default)",
        "gate_off": "Gate off",
        "aspect_free_gate": "Aspect-free gate",
    }
    for key, label in labels.items():
        row = re.search(r"<tr><Td>" + re.escape(label) + r"</Td>(.*?)</tr>", page).group(1)
        cells = re.findall(r"<Td right>(\d+)</Td>", row)
        expected = [sum(s["crossings"][key][k] for s in seqs) for k in ("tp", "fp", "fn")]
        expected.append(sum(s["id_switches"][key] for s in seqs))
        assert [int(c) for c in cells] == expected
    for phrase in (
        "not supported",
        "turning traffic at busy junctions",
        "library default stays unchanged",
        'preset("traffic")',
        "SVMOT_GATE_TEST_PROTOCOL.md",
    ):
        assert phrase in page


def test_site_extra_svmot_numbers_match_the_committed_result() -> None:
    import json

    result = json.loads((ROOT / "experiments/svmot_extra_scenes_v1_result.json").read_text())
    crossings = [s["crossings"] for s in result["sequences"].values()]
    on, off = (sum(c[v]["fn"] for c in crossings) for v in ("gate_on", "gate_off"))
    total = sum(c["reference"] for c in crossings)
    for page in ("research-writeup/ResearchWriteup.tsx", "benchmark-hub/BenchmarkHub.tsx"):
        text = (ROOT / "src/features" / page).read_text()
        assert f"{on} → {off} of {total}" in text
        assert "extra evidence" in text


def test_writeup_closing_names_the_traffic_follow_up_and_its_limits() -> None:
    page = (ROOT / "src/features/research-writeup/ResearchWriteup.tsx").read_text()
    closing = page.split('<section aria-labelledby="takeaway">', 1)[1].split("</section>", 1)[0]
    for phrase in (
        "traffic follow-up",
        'preset("traffic")',
        "not a new default",
        "GATE_MISS_EXPLANATION.md",
        "mostly straight roads",
        "one detector",
        "no test yet at busy turning junctions",
        "independent venue",
    ):
        assert phrase in closing
    assert "moves much further between frames" not in page


def test_gate_finding_page_matches_the_frozen_results_and_is_routed() -> None:
    import json

    page = (ROOT / "src/features/gate-finding/GateFinding.tsx").read_text()
    gram = json.loads((ROOT / "experiments/gram_rtm_gate_v1_result.json").read_text())
    main = [s["main"]["cancel"] for s in gram["sequences"].values()]
    gram_on, gram_off = (sum(m[v]["fn"] for m in main) for v in ("gate_on", "gate_off"))
    svmot = json.loads((ROOT / "experiments/svmot_gate_v1_result.json").read_text())
    cross = [s["crossings"] for s in svmot["sequences"].values()]
    sv_on, sv_off = (sum(c[v]["fn"] for c in cross) for v in ("gate_on", "gate_off"))
    labels = json.loads((ROOT / "experiments/svmot_label_boxes_v1_result.json").read_text())
    pooled = labels["pooled"]
    for phrase in (
        f"{gram_on} → {gram_off}",
        f"{sv_on} → {sv_off}",
        "169 → 112",
        "69 → 22",
        f"{labels['gap']['gate_off']} of {pooled['reference']}",
        "180",
        "192",
        "Not supported",
        "What this does not show",
        'preset("traffic")',
    ):
        assert phrase in page
    app = (ROOT / "src/App.tsx").read_text()
    assert "'/research/motion-gate'" in app and "'/gate'" in app
    routes = (ROOT / "vercel.json").read_text()
    assert '"/research/motion-gate/?"' in routes and '"/gate/?"' in routes
