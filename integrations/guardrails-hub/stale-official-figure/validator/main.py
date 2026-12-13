"""Guardrails AI validator: an official US amount that has been replaced, stated as if it were current."""
from typing import Any, Callable, Dict, Optional

from guardrails.validator_base import ErrorSpan, FailResult, PassResult, ValidationResult, Validator, register_validator

from .core import find_stale, fix, load_table


@register_validator(name="financeratecalc/stale_official_figure", data_type="string")
class StaleOfficialFigure(Validator):
    """Fails when the text states, for a date on or after a change, the amount that was in force before it.

    Covers the amounts in the bundled table (FinanceRateCalc rules/expiring.json): IRS retirement plan limits, IRS
    inflation adjustments, Social Security COLA and wage base, Medicare Part A and B amounts, FHFA conforming loan
    limits, at the change of 1 January 2027. No model is called and nothing is sent anywhere.

    Args:
        as_of: the date the answer is for, YYYY-MM-DD. Default: today (UTC). May also be passed per call in
            metadata["as_of"].
        on_fail: "fix" replaces each reported amount with the one in force; the words around it are not changed.
    """

    def __init__(self, as_of: Optional[str] = None, on_fail: Optional[Callable] = None):
        super().__init__(on_fail=on_fail, as_of=as_of)
        self._as_of = as_of
        self._table = load_table()

    def validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        text = str(value)
        found = find_stale(text, (metadata or {}).get("as_of") or self._as_of, self._table)
        if not found:
            return PassResult()
        lines = [f"{f['stated']}: {f['why']}; in force from {f['value_from']}: {f['current_value_text']} "
                 f"({f['item']}; {f['issuer']}; {f['rule']})" for f in found]
        spans = [ErrorSpan(start=f["position"], end=f["position"] + len(f["stated"].lstrip("$ ")), reason=f["why"]) for f in found]
        return FailResult(error_message="Stale official figure. " + " | ".join(lines), fix_value=fix(text, found), error_spans=spans)
