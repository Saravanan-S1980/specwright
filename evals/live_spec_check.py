"""Live end-to-end check of the Spec tab's path (Session 33, ADR 0047): specify, review, accept, then the PRD, on CareSlot.

Run from the repo root:
  python evals/live_spec_check.py [--feature FT-1] [--max-cost 6]
It calls the real API routes (in-process, through FastAPI's test client) with the real models (Sonnet writes, Opus checks),
on a temporary database, never the product's. It needs SPECWRIGHT_API_KEY and no Voyage key. It costs a few dollars.

What it does, in the order a PM would. The review choices are mine, scripted so the run is repeatable. They are not a PM's judgment.
 1. Seed CareSlot: the 11 evidence files, the 13 problems and the accepted features of the saved `prd_v1` set. One feature is
    accepted (the PRD gate needs a spec for every ACCEPTED feature, so one keeps the run cheap).
 2. The PRD is refused with 409: the feature has no accepted spec.
 3. Write the spec (POST .../spec). Read what is waiting by weight.
 4. Review: the first decision is edited, the second rejected with a reason, every other decision, question and check is
    confirmed one by one, and the defaults are accepted a section at a time. Then accept the spec.
 5. Write the PRD. Read the Functional specification section: the edit is there as the PM's decision, the rejection is not.
 6. Write the spec again (version 2). Project memory shows the writer the earlier decisions. Does the rejected line come back?

It passes if steps 2 to 5 behave as described. Step 6 is reported, not judged: one run shows the design works once, not how often.
"""

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "evals"))

# The temporary database has to be named before the app is imported: the stores read the setting when they are built.
os.environ["SPECWRIGHT_DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp(prefix='specwright_live_spec_')}/live.db"

from fastapi.testclient import TestClient  # noqa: E402

from app import llm  # noqa: E402
from app.config import settings  # noqa: E402
from app.main import EVIDENCE, FEATURES, PROBLEMS, app  # noqa: E402
from app.schemas import ProblemList  # noqa: E402
from app.stages.define import Feature  # noqa: E402
from app.stages.specify import SECTIONS  # noqa: E402
from run_evals import load_evidence, read_trace_since, usage_and_cost  # noqa: E402
from run_prd_evals import DATASETS_DIR, RESULTS_DIR  # noqa: E402

PROJECT = "careslot-live"
WHO = "live-check"
EDIT = "A patient who cancels inside two hours keeps their slot released to the waitlist, and the clinic is told."
REASON = "Not for the first release."


def main() -> None:
    p = argparse.ArgumentParser(description="Specify, review, accept and write the PRD, live, on CareSlot.")
    p.add_argument("--feature", default="FT-1")
    p.add_argument("--max-cost", type=float, default=6.0, help="stop before step 5 if the spec steps already cost more than this")
    args = p.parse_args()
    if not settings.api_key:
        sys.exit("Set SPECWRIGHT_API_KEY first. This check calls the real models.")

    out: list[str] = []

    def say(line: str = "") -> None:
        print(line)
        out.append(line)

    offset = llm.TRACE_PATH.stat().st_size if llm.TRACE_PATH.exists() else 0
    client = TestClient(app)
    base = f"/projects/{PROJECT}"

    # 1. seed
    evidence = load_evidence(DATASETS_DIR / "clinic_mixed_v1.1")
    from app.schemas import SourceType
    EVIDENCE.add_file(PROJECT, evidence, file_index=1, filename="careslot.txt", source_type=SourceType.interview)
    problems = ProblemList.model_validate_json((DATASETS_DIR / "define_v1" / "problems.json").read_text(encoding="utf-8")).problems
    PROBLEMS.replace(PROJECT, problems)
    saved = json.loads((DATASETS_DIR / "prd_v1" / "accepted_features.json").read_text(encoding="utf-8"))["features"]
    FEATURES.save_defined(PROJECT, [Feature.model_validate(f) for f in saved if f["id"] == args.feature], PROBLEMS.version(PROJECT))
    assert client.patch(f"{base}/features/{args.feature}", json={"status": "accepted", "changed_by": WHO}).status_code == 200
    say(f"1. Seeded CareSlot: {len(evidence)} evidence items, {len(problems)} problems, {args.feature} accepted.")

    # 2. the gate
    gate = client.post(f"{base}/prd")
    say(f"2. PRD before any spec: HTTP {gate.status_code}. {gate.json().get('detail', '')[:200]}")
    gate_ok = gate.status_code == 409 and args.feature in gate.text

    # 3. write the spec
    r = client.post(f"{base}/features/{args.feature}/spec")
    if r.status_code != 200:
        sys.exit(f"Writing the spec failed: HTTP {r.status_code} {r.text[:400]}")
    spec = r.json()
    flagged = [f for f in spec["citations"]["findings"] if not f["supported"]]
    say(f"3. Spec v{spec['version']} written: {len(spec['lines'])} lines, waiting by weight {spec['pending']}, "
        f"code checks {'pass' if spec['code_checks_passed'] else 'FAIL'}, citation checker flagged {len(flagged)} evidence line(s) (now checks), cost ${spec['cost_usd']:.2f}.")
    cannot_accept = client.post(f"{base}/features/{args.feature}/spec/{spec['version']}/accept").status_code == 409
    say(f"   Accepting before any review: {'refused (409), as it should be' if cannot_accept else 'NOT refused'}.")

    # 4. review
    url = f"{base}/features/{args.feature}/spec/{spec['version']}"
    decisions = [l for l in spec["lines"] if l["status"] == "pending" and l["weight"] == "decision"]
    edited, rejected = decisions[0], decisions[1]
    calls = [{"ref": edited["ref"], "action": "edit", "text": EDIT}, {"ref": rejected["ref"], "action": "reject", "reason": REASON}]
    calls += [{"ref": l["ref"], "action": "confirm"} for l in spec["lines"]
              if l["status"] == "pending" and l["weight"] != "default" and l["ref"] not in {edited["ref"], rejected["ref"]}]
    for c in calls:
        assert client.post(f"{url}/review", json={**c, "reviewed_by": WHO}).status_code == 200, c
    for section in SECTIONS:
        assert client.post(f"{url}/accept-defaults", json={"section": section, "reviewed_by": WHO}).status_code == 200, section
    accepted = client.post(f"{url}/accept", json={"accepted_by": WHO})
    say(f"4. Reviewed {len(calls)} lines one by one (1 edited, 1 rejected), accepted the defaults in {len(SECTIONS)} sections. "
        f"Accept: HTTP {accepted.status_code}.")
    if accepted.status_code != 200:
        sys.exit(f"Accepting failed: {accepted.text[:600]}")
    say(f"   Edited line:   {edited['ref']}\n     writer: {edited['text']}\n   Rejected line: {rejected['ref']}\n     writer: {rejected['text']}")

    spent = usage_and_cost(read_trace_since(offset))["cost_usd"]
    if spent > args.max_cost:
        sys.exit(f"The spec steps already cost ${spent:.2f}, over --max-cost {args.max_cost}. Stopping before the PRD.")

    # 5. the PRD
    prd_response = client.post(f"{base}/prd")
    if prd_response.status_code != 200:
        sys.exit(f"Writing the PRD failed: HTTP {prd_response.status_code} {prd_response.text[:600]}")
    prd = prd_response.json()
    md = prd["markdown"]
    section = md.split("## Functional specification", 1)[1].split("\n## ", 1)[0] if "## Functional specification" in md else ""
    failed = [c["name"] for c in prd["code_checks"] if not c["passed"]]
    say(f"5. PRD v{prd['version']}: code checks {len(prd['code_checks']) - len(failed)} of {len(prd['code_checks'])} pass"
        f"{' (failed: ' + ', '.join(failed) + ')' if failed else ''}. Functional specification section: {len(section.splitlines())} lines.")
    prd_ok = (bool(section) and EDIT in section and rejected["text"] not in section and not failed)
    say(f"   The edited line is in the section as the PM's decision: {EDIT in section}. The rejected line is absent: {rejected['text'] not in section}.")

    # 6. project memory: write the spec again
    again = client.post(f"{base}/features/{args.feature}/spec")
    v2 = again.json() if again.status_code == 200 else {}
    texts = [l["text"] for l in v2.get("lines", [])]
    came_back = [t for t in texts if t == rejected["text"]]
    similar = [t for t in texts if t != rejected["text"] and rejected["text"][:40].lower() in t.lower()]
    log = client.get(f"{base}/decisions").json() if client.get(f"{base}/decisions").status_code == 200 else None
    say(f"6. Spec v{v2.get('version')} written with project memory on: waiting by weight {v2.get('pending')}. "
        f"The rejected line came back word for word: {bool(came_back)}. A near copy: {bool(similar)}.")
    if log is not None:
        items = log.get("items", log) if isinstance(log, dict) else log
        say(f"   The decisions log holds {len(items)} item(s); spec-line decisions are kept apart for the spec writer.")

    usage = usage_and_cost(read_trace_since(offset))
    passed = gate_ok and cannot_accept and prd_ok and spec["code_checks_passed"]
    say("")
    say(f"Result: {'PASS' if passed else 'FAIL or unclear, read the steps above'}. Cost ${usage['cost_usd']:.2f}, {usage['api_calls']} model calls.")
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    path = RESULTS_DIR / f"{stamp}_live_spec_check.md"
    path.write_text(
        f"# Live spec check: {args.feature} on CareSlot, specify to PRD\n\n- Spec prompt `{settings.specify_prompt}`, writer {settings.model_main}\n"
        "- The review choices are scripted (one edit, one rejection, the rest confirmed), not a PM's judgment.\n\n"
        + "\n".join(out) + "\n\n## Functional specification as the PRD printed it\n\n" + section.strip() + "\n", encoding="utf-8")
    (RESULTS_DIR / f"{stamp}_live_spec_check.json").write_text(json.dumps({
        "feature": args.feature, "passed": passed, "gate_ok": gate_ok, "accept_before_review_refused": cannot_accept,
        "spec_pending": spec["pending"], "spec_lines": len(spec["lines"]), "flagged_evidence_lines": len(flagged),
        "prd_code_checks_failed": failed, "edit_in_prd": EDIT in section, "rejected_absent": rejected["text"] not in section,
        "rejected_came_back_verbatim": bool(came_back), "near_copy": bool(similar), "usage": usage}, indent=2), encoding="utf-8")
    print(f"Saved to {path}")


if __name__ == "__main__":
    main()
