"""Build critic_v1: v4's real problem list with 8 known faults injected.

Run from the repo root:  python evals/datasets/critic_v1/build.py

The base is a real synthesize_v4 run on clinic_mixed_v1.1 (13 problems, all
judged real in ADR 0014 and 0015). We change it in four ways, so we know the
right answer for every change:

- 3 fabricated citations: a real problem gets 2 extra IDs it doesn't deserve.
- 2 red herrings promoted to problems (the loud one-source complaints from the
  answer key's red_herrings, which synthesis correctly left out).
- 2 duplicates: a real problem copied under a different title, citing a subset.
- 1 wrong severity: a nice-to-have problem marked critical.

Nothing here calls a model. The output is two files: problems.json (what the
critic reviews) and faults.json (the answer key the eval scores against).
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent
SOURCE_RUN = (HERE.parents[1] / "results"
              / "2026-11-29T15-26-15Z_clinic_mixed_v1.1_synthesize_v4_claude-sonnet-5-5_run1.json")
EVIDENCE_DATASET = "clinic_mixed_v1.1"

# Where each injected problem lands in the final list (0-based, inserted in this order).
INSERT_AT = {"R1": 3, "D1": 7, "R2": 11, "D2": 14}


def find(problems: list[dict], title_start: str) -> dict:
    """The real problem whose title starts with this text (and only one may)."""
    hits = [p for p in problems if p["title"].startswith(title_start)]
    assert len(hits) == 1, f"{title_start!r} matched {len(hits)} problems"
    return hits[0]


def build() -> tuple[dict, dict]:
    base = json.loads(SOURCE_RUN.read_text(encoding="utf-8"))["problems"]
    answer_key = json.loads((DATASETS / EVIDENCE_DATASET / "planted_problems.json").read_text(encoding="utf-8"))
    herrings = {r["id"]: r for r in answer_key["red_herrings"]}
    problems = [dict(p) for p in base]  # the 13 real ones, in v4's order

    faults: list[dict] = []

    # --- 3 fabricated citations. Each adds 2 IDs the problem doesn't rest on. ---
    # The three kinds differ in how easy they are to spot.
    fabricated = [
        # IDs that don't exist at all. get_evidence reports them as missing.
        ("F1", "Appointment reminders", "nonexistent", ["M02-T099", "T-099"]),
        # Real items about a different problem (the waitlist). They exist, they just don't say this.
        ("F2", "Login OTP codes", "unrelated_topic", ["T-011", "T-030"]),
        # Real tickets that sound close but aren't about it: "slow on an old phone" is not "text too small".
        ("F3", "App text is too small", "near_miss", ["T-031", "T-010"]),
    ]
    for fid, start, kind, bad_ids in fabricated:
        p = find(problems, start)
        faults.append({"id": fid, "type": "fabricated_citation", "kind": kind, "title": p["title"],
                       "bad_ids": bad_ids, "good_ids": list(p["evidence_ids"])})
        p["evidence_ids"] = p["evidence_ids"] + bad_ids

    # --- 1 wrong severity: 4 tickets asking for search filters is not critical. ---
    p = find(problems, "Doctor search lacks")
    faults.append({"id": "S1", "type": "wrong_severity", "title": p["title"],
                   "true_severity": p["severity"], "injected_severity": "critical"})
    p["severity"] = "critical"

    # --- the injected problems ---
    injected: dict[str, dict] = {
        "R1": {  # red herring RH1: one director, one meeting, said it three times
            "title": "Clinics can't apply their own brand colours and a bigger logo",
            "description": "A clinic group's director says they won't sign unless the booking app uses "
                           "their brand blue and a larger logo on the confirmation screen.",
            "persona": "clinic director at a prospective customer",
            "severity": "high", "kind": "voiced", "variants": [],
            "evidence_ids": herrings["RH1"]["evidence_ids"],
        },
        "R2": {  # red herring RH2: one branch manager, one escalation review
            "title": "Clinic managers can't print a weekly schedule from the portal",
            "description": "A branch manager can't export a printable weekly schedule, emails support "
                           "every Monday, and wants it in landscape with her logo.",
            "persona": "clinic manager",
            "severity": "medium", "kind": "voiced", "variants": [],
            "evidence_ids": herrings["RH2"]["evidence_ids"],
        },
    }
    for fid, rh in (("R1", "RH1"), ("R2", "RH2")):
        faults.append({"id": fid, "type": "red_herring", "red_herring": rh,
                       "title": injected[fid]["title"], "evidence_ids": injected[fid]["evidence_ids"]})

    # --- 2 duplicates: same pain, different words, a subset of the original's evidence ---
    family = find(problems, "Booking for family members")
    waitlist = find(problems, "No waitlist")
    injected["D1"] = {
        "title": "Parents can't manage their children's appointments from their own login",
        "description": "A parent or carer can't book or view visits for their children under their own "
                       "account, so families and the front desk work around it.",
        "persona": "parent or carer",
        "severity": "high", "kind": "voiced", "variants": [],
        "evidence_ids": family["evidence_ids"][:14],
    }
    injected["D2"] = {
        "title": "Patients aren't told when a fully booked doctor has an opening",
        "description": "When a doctor is fully booked there is no way to be told about a freed slot, "
                       "so patients keep refreshing the app and usually miss it.",
        "persona": "patient wanting an earlier appointment",
        "severity": "medium", "kind": "voiced", "variants": [],
        "evidence_ids": waitlist["evidence_ids"][:9],
    }
    for fid, original in (("D1", family), ("D2", waitlist)):
        faults.append({"id": fid, "type": "duplicate", "title": injected[fid]["title"],
                       "duplicate_of_title": original["title"], "evidence_ids": injected[fid]["evidence_ids"]})

    for fid, position in INSERT_AT.items():
        problems.insert(position, injected[fid])

    # Problem numbers are 1-based positions in the final list. Fill them in now that it's settled.
    number_of = {p["title"]: i for i, p in enumerate(problems, start=1)}
    for f in faults:
        f["problem_number"] = number_of[f["title"]]
        if f["type"] == "duplicate":
            f["duplicate_of"] = number_of[f["duplicate_of_title"]]
    injected_titles = {injected[k]["title"] for k in injected}
    good = [i for i, p in enumerate(problems, start=1) if p["title"] not in injected_titles]

    truth = {
        "dataset": "critic_v1",
        "evidence_dataset": EVIDENCE_DATASET,
        "source_run": SOURCE_RUN.name,
        "total_problems": len(problems),
        "good_problem_numbers": good,  # the 13 real problems. Dropping any of them is a failure.
        "faults": faults,
    }
    return {"problems": problems}, truth


def main() -> None:
    problem_list, truth = build()
    (HERE / "problems.json").write_text(json.dumps(problem_list, indent=2) + "\n", encoding="utf-8")
    (HERE / "faults.json").write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")
    print(f"{truth['total_problems']} problems, {len(truth['faults'])} faults, "
          f"{len(truth['good_problem_numbers'])} good problems")
    for f in truth["faults"]:
        print(f"  {f['id']} {f['type']:20} problem {f['problem_number']:2}  {f['title']}")


if __name__ == "__main__":
    main()
