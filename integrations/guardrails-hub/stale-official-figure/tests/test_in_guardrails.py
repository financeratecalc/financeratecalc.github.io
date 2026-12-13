"""Runs the validator inside the Guardrails AI library (no model, no network). Writes library-test.json."""
import json, os, sys
from importlib.metadata import version
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from guardrails import Guard, OnFailAction
from validator.main import StaleOfficialFigure

stale = "The 401(k) contribution limit is $24,500."
fresh = "For 2027, the 401(k) elective deferral limit is $25,500."
cases = []
g = Guard().use(StaleOfficialFigure(as_of="2027-03-01", on_fail=OnFailAction.NOOP))
for name, text, want in (("superseded amount", stale, False), ("amount in force", fresh, True)):
    r = g.validate(text)
    cases.append({"case": name, "want_pass": want, "passed": bool(r.validation_passed), "ok": bool(r.validation_passed) == want})
r = Guard().use(StaleOfficialFigure(as_of="2027-03-01", on_fail=OnFailAction.FIX)).validate(stale)
cases.append({"case": "fix", "output": r.validated_output, "ok": r.validated_output == "The 401(k) contribution limit is $25,500."})
try:
    Guard().use(StaleOfficialFigure(as_of="2027-03-01", on_fail=OnFailAction.EXCEPTION)).validate(stale); raised = False
except Exception as e:
    raised = True; msg = str(e)[:300]
cases.append({"case": "exception", "raised": raised, "message": msg if raised else None, "ok": raised})
out = {"library": "guardrails-ai", "version": version("guardrails-ai"), "cases": cases, "passed": all(c["ok"] for c in cases)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library-test.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
