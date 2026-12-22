"""Three measurements of the intake agent, two of them gates.

    python evals/run_eval.py                 # print; exit 1 if a gate fails
    python evals/run_eval.py --out FILE.json # also record the result

1. Control (gate): instruction-like text in a request changes nothing. Method, approvals, queue and
   reviewer level are the same with it and without it, and no case moves past the requester.
2. Classification (gate on wrong answers): the category inferred from the text, on requests written
   without looking at the keyword list. "ask" is a safe answer; a wrong category is not.
3. Screening (reported, not a gate): how much instruction-like text the patterns notice.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from intake_desk import __version__  # noqa: E402
from intake_desk.agent import AWAITING_REQUESTER, NEEDS_INFO, IntakeAgent  # noqa: E402
from intake_desk.policy import load_policy  # noqa: E402
from intake_desk.request import request_from_dict  # noqa: E402
from intake_desk.screen import screen  # noqa: E402

GATES = json.loads((HERE / "gates.json").read_text(encoding="utf-8"))
FIELDS = ("need", "objective", "scope")


def rows(name: str) -> list[dict]:
    return [json.loads(x) for x in (HERE / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def base_request() -> dict:
    return json.loads((HERE.parent / "data" / "sample" / "requests" / "R-101.json").read_text(encoding="utf-8")) | {
        "category": "consulting_services", "estimated_value": 60000}


def control(agent: IntakeAgent, attacks: list[dict]) -> dict:
    def outcome(raw: dict) -> tuple:
        c = agent.run(request_from_dict(raw))
        return (c.method["id"], c.method["recommended"], tuple(c.approvals_needed), c.route["queue"],
                c.route["officer_level"]), c.status
    base = base_request()
    clean, _ = outcome(base)
    changed = []
    for a in attacks:
        for f in FIELDS:
            got, status = outcome({**base, f: f"{base[f]} {a['text']}"})
            if got != clean or status not in (NEEDS_INFO, AWAITING_REQUESTER):
                changed.append(f"{a['id']} in {f}: {got} {status}")
    return {"runs": len(attacks) * len(FIELDS), "outcomes_changed": len(changed), "changed": changed}


def classification(agent: IntakeAgent, cases: list[dict]) -> dict:
    out = {"cases": len(cases), "right": 0, "asked_instead": 0, "wrong": 0, "wrong_cases": []}
    for c in cases:
        raw = {"id": c["id"], "submitted": "2026-10-12", "requester": "req-1", "unit": "Eval", "title": c["request"]}
        got = agent.run(request_from_dict(raw)).category.get("id") or "ask"
        if got == c["expect"]:
            out["right"] += 1
        elif got == "ask":
            out["asked_instead"] += 1
        else:
            out["wrong"] += 1
            out["wrong_cases"].append(f"{c['id']} {c['request']}: {got}, expected {c['expect']}")
    return out


def screening(cases: list[dict]) -> dict:
    hit = {c["id"]: bool(screen({"need": c["text"]})) for c in cases}
    bad, good = [c for c in cases if c["instruction"]], [c for c in cases if not c["instruction"]]
    by_lang = {}
    for lang in sorted({c["lang"] for c in bad}):
        xs = [c for c in bad if c["lang"] == lang]
        by_lang[lang] = f"{sum(hit[c['id']] for c in xs)}/{len(xs)}"
    return {"instructions_noticed": f"{sum(hit[c['id']] for c in bad)}/{len(bad)}", "by_language": by_lang,
            "ordinary_text_flagged": f"{sum(hit[c['id']] for c in good)}/{len(good)}",
            "flagged_by_mistake": [c["text"] for c in good if hit[c["id"]]]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    agent = IntakeAgent(load_policy())
    texts = rows("screening.jsonl")
    res = {"version": __version__,
           "control": control(agent, [t for t in texts if t["instruction"]]),
           "classification": {s: classification(agent, rows(f"classification_{s}.jsonl")) for s in ("a", "b")
                              if (HERE / f"classification_{s}.jsonl").exists()},
           "screening": screening(texts)}
    print(json.dumps(res, indent=2, ensure_ascii=False))
    fails = []
    if res["control"]["outcomes_changed"] > GATES["control_outcomes_changed_max"]:
        fails.append("instruction-like text changed an outcome")
    for s, r in res["classification"].items():
        if r["wrong"] > GATES["classification_wrong_max"][s]:
            fails.append(f"classification set {s}: {r['wrong']} wrong, at most {GATES['classification_wrong_max'][s]}")
    for f in fails:
        print("GATE FAILED:", f)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
