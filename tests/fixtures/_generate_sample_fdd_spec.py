"""Generate a sample FDD-grade spec from the breakfast-cafe fixture set.

This is NOT a test file (no `test_` prefix, no assertions). It is a manual
pipeline-validation helper: it loads the fixture evidence/menu/reviews under
``tests/fixtures/`` into a scratch project, drives the real FDD-grade analyzers
end-to-end via the plugin's public API, writes the rendered 29-section spec,
and runs the gap-checker to report what passed.

Consumers (future tests or workers) can reuse the fixture files independently:
  - breakfast_cafe_evidence.jsonl     (EvidenceItem stream, labeled facts)
  - breakfast_cafe_menu_text.txt      (plain-text menu for b2s_extract_menu)
  - breakfast_cafe_reviews.json       (review array for b2s_mine_reviews)
  - breakfast_cafe_business_profile.json (reference/target profile)

Usage:
    python tests/fixtures/_generate_sample_fdd_spec.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Drive the project data into a scratch dir so nothing touches the real
# projects root during manual validation.
SCRATCH = tempfile.mkdtemp(prefix="b2s_fixture_")
os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = SCRATCH

# _plugin_loader.py lives in tests/, one level up from this fixtures/ dir.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _plugin_loader import load_plugin  # noqa: E402

plugin = load_plugin()

from business_to_spec.evidence import add_evidence_item, ExtractedFact as EF  # noqa: E402
from business_to_spec.models import Confidence  # noqa: E402
from business_to_spec.tools import (  # noqa: E402
    init_project,
    extract_menu,
    mine_reviews,
    build_fdd_models as gen_fdd_tool,
)
from business_to_spec.analyzers.fdd_grade import gap_check_fdd_grade  # noqa: E402
from business_to_spec.storage import outputs_dir, read_text  # noqa: E402

FIXTURES = Path(__file__).resolve().parent

PROJECT_ARGS = {
    "reference_business": "Sunny Lane Breakfast Cafe",
    "business_type": "breakfast-cafe",
    "reference_location": "Canggu, Bali",
    "target_location": "Ubud, Bali",
    "depth": "fdd_grade",
}


def _seed_evidence(pid: str) -> int:
    """Load the fixture JSONL and seed EvidenceItems with their labeled facts."""
    path = FIXTURES / "breakfast_cafe_evidence.jsonl"
    count = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            facts = [
                EF(
                    fact_id=f["fact_id"],
                    claim=f["claim"],
                    field=f.get("field", ""),
                    evidence_quote=f.get("evidence_quote", ""),
                    confidence=f.get("confidence", Confidence.UNKNOWN.value),
                    confidence_score=float(f.get("confidence_score", 0.0)),
                )
                for f in rec.get("extracted_facts", [])
            ]
            add_evidence_item(
                project_id=pid,
                source_type=rec["source_type"],
                source_name=rec.get("source_name", ""),
                url=rec.get("url", ""),
                title=rec.get("title", ""),
                raw_text=rec.get("raw_text", ""),
                extracted_facts=facts,
            )
            count += 1
    return count


def main() -> None:
    init = json.loads(init_project(PROJECT_ARGS))
    pid = init["project_id"]
    print(f"[init] project_id={pid}")

    ev_count = _seed_evidence(pid)
    print(f"[seed] evidence items={ev_count}")

    menu_text = (FIXTURES / "breakfast_cafe_menu_text.txt").read_text(encoding="utf-8")
    menu = json.loads(extract_menu({"project_id": pid, "text": menu_text, "currency_hint": "IDR"}))
    print(f"[menu] items={len(menu['menu_items'])} hero={menu['hero_items']}")

    reviews = json.loads((FIXTURES / "breakfast_cafe_reviews.json").read_text(encoding="utf-8"))
    mined = json.loads(mine_reviews({"project_id": pid, "reviews": reviews, "business_type": "breakfast-cafe"}))
    kas = mined.get("kasavana_matrix", {})
    print(f"[reviews] mentions={len(mined['analysis'].get('product_mentions', []))} kasavana_classified={kas.get('classified')}")

    spec = gen_fdd_tool({"project_id": pid, "business_type": "breakfast-cafe", "target_location": "Ubud, Bali"})
    spec = json.loads(spec)
    print(f"[spec] success={spec.get('success')} coverage_pct={spec.get('coverage_pct')} evidence_summary={spec.get('evidence_summary')}")
    print(f"[spec] spec_path={spec.get('spec_path')} json_path={spec.get('json_path')}")

    spec_md_path = outputs_dir(pid) / "fdd_grade_spec.md"
    spec_md = read_text(spec_md_path)
    gap = gap_check_fdd_grade(spec_md)
    print("[gap] passed=", gap["passed"])
    print("[gap] missing_sections=", [s["title"] for s in gap["missing_sections"]])
    print("[gap] missing_appendices=", [a["title"] for a in gap["missing_appendices"]])
    print("[gap] unlabeled_claims=", len(gap["unlabeled_claims"]))
    print("[gap] label_counts=", gap["label_counts"])

    # Copy the rendered sample spec next to the fixtures for manual inspection.
    out = FIXTURES / "sample_fdd_grade_spec.md"
    shutil.copyfile(spec_md_path, out)
    print(f"[sample] wrote {out} ({len(spec_md)} bytes)")


if __name__ == "__main__":
    main()
