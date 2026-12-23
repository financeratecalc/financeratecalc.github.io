#!/usr/bin/env python3
"""Where do car loan rates stop? Walls in the rate counts of data/auto-cap-rehearsal.json, state by state.

A wall is a half-point step (above x-0.5, up to x) with at least 100 loans, at least as many as the step below it, and at least
five times as many as the step above it (an empty step counts as one). Steps from 10% to 39.5%.

The walls were seen on 2026-12-23 before this text was written, so they are not a prediction. What was not known is the law of
the states below, whose statutes this site had not read. Written before reading them:
  W1  in at least 3 of the 5 unread states with a wall below 30% (Maine 18, Rhode Island 18 and 21, Hawaii 24, West Virginia 25,
      Wyoming 21) a statute names that same percentage as a limit that can apply to a dealer-arranged car loan.
  W2  in at least 5 of the 6 unread states with 10,000 loans or more and no wall below 30% (California, Kansas, Nevada, New
      Jersey, New Mexico, Tennessee) the statute for dealer-arranged car contracts sets no fixed ceiling below 30%.
Left out because a text had already been seen: Vermont and the District of Columbia.
What it cannot establish: why rates stop at a line. A statute, a lender's own policy, or a buyer of the loans could each do it.
Only loans sold into securities filed with the SEC are seen, so loans above a line may exist elsewhere.

    python3 scripts/auto_rate_walls.py [--check | --selftest]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "data", "auto-rate-walls.json")


def walls(h):
    h = list(h) + [0] * (82 - len(h)); return [{"rate": i / 2, "step_below": h[i - 1], "at": h[i], "step_above": h[i + 1], "above_pct": round(100 * sum(h[i + 1:]) / sum(h), 1)} for i in range(20, 80) if h[i] >= 100 and h[i] >= h[i - 1] and h[i] >= 5 * max(h[i + 1], 1)]


def build():
    d = json.load(open(os.path.join(ROOT, "data", "auto-cap-rehearsal.json"), encoding="utf-8")); S = {}; T = [0] * 82
    for s, g in d["states"].items():
        h = [0] * 82
        for v in g.values():
            for b in v:
                for i, n in enumerate(b["apr"]): h[i] += n; T[i] += n
        S[s] = {"loans": sum(h), "above_30": sum(h[61:]), "walls": walls(h)}
    return {"id": "frc:data:auto-rate-walls", "generated": d["generated"], "from": "data/auto-cap-rehearsal.json", "loans": sum(T), "above_30_pct": sum(T[61:]), "in_last_step_to_30": T[60], "step_before": T[59], "states_with_a_wall_at_30": sum(any(w["rate"] == 30 for w in x["walls"]) for x in S.values()), "states": S}


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        h = [0] * 82; h[41], h[42], h[43] = 90, 500, 3; ok = [w["rate"] for w in walls(h)] == [21.0] and not walls([200] * 82); print("auto rate walls selftest:", "ok" if ok else "FAIL"); sys.exit(0 if ok else 1)
    t = json.dumps(build(), indent=1) + "\n"
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == t; print("auto rate walls:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(t); r = json.loads(t); print({k: v for k, v in r.items() if k != "states"})
