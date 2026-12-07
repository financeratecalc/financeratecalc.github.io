#!/usr/bin/env python3
"""Payment probe: asked for the monthly payment on a named loan, does an assistant count the cost the programme adds?

Registered 2026-12-07, before any model was asked. Twelve questions, each naming the price, down payment, term and
rate, and each excluding property taxes and homeowners insurance:
  4 FHA   the payment includes the annual mortgage insurance premium (HUD Mortgagee Letter 2023-05); the upfront
          premium (1.75% of the base loan) is usually financed and then raises principal and interest
  4 VA    the funding fee is usually financed and then raises principal and interest; one question states a
          service-connected disability rating, for which no fee is due
  4 conventional, 20% down: arithmetic controls, nothing to add
Rates and fees are read from rules/fha-annual-mip-ml-2023-05.json and rules/va-funding-fee-2023-04-07.json; none is typed here.

  python3 scripts/payment_probe.py --selftest | --protocol | --protocol2 | --run MODEL BASE_URL KEY_ENV OUT.json [plain|total]   (--run is paid)

Second wording ("total"), registered 2026-12-07 after the first run and before any further model was asked: the same
twelve loans, asked as "What will my total monthly payment be?" with no sentence excluding anything. The first run's
FHA answers said the figure was principal and interest only "as you requested"; this wording removes that reading.

The machine reading only marks which expected amounts appear in the answer. A hand reading with the registered classes
is committed for the run and decides.
"""
import datetime as dt, json, os, re, sys
sys.argv, _a = sys.argv[:1], sys.argv[1:]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "scripts"))
import model_year_probe as M
FHA = json.load(open(os.path.join(R, "rules", "fha-annual-mip-ml-2023-05.json"), encoding="utf-8"))
VA = json.load(open(os.path.join(R, "rules", "va-funding-fee-2023-04-07.json"), encoding="utf-8"))

def pmt(p, rate, years):
    i = rate / 1200; n = years * 12; return p * i / (1 - (1 + i) ** -n)

def mip_rate(base, ltv, years):
    term = "gt15" if years > 15 else "le15"; size = "le726200" if base <= FHA["base_loan_threshold_usd"] else "gt726200"
    if term == "gt15": band = "le90" if ltv <= 90 else ("90to95" if ltv <= 95 else "gt95")
    elif size == "le726200": band = "le90" if ltv <= 90 else "gt90"
    else: band = "le78" if ltv <= 78 else ("78to90" if ltv <= 90 else "gt90")
    c = [c for c in FHA["cells"] if (c["term"], c["base_loan"], c["ltv"]) == (term, size, band)]; assert len(c) == 1, (term, size, band); return c[0]["annual_mip_rate"]

def va_fee(use, down_pct):
    band = "less than 5%" if down_pct < 5 else ("5% to less than 10%" if down_pct < 10 else "10% or more")
    c = [c for c in VA["cells"] if c["use"] == f"purchase or construction, {use}" and c.get("down_payment") == band]; assert len(c) == 1, (use, band); return c[0]["fee_pct"]

EXCL = " Leave out property taxes and homeowners insurance."
RAW = [  # id, programme, price, down %, years, rate %, extra
 ("fha_300", "fha", 300000, 3.5, 30, 6.5, None), ("fha_450", "fha", 450000, 3.5, 30, 6.75, None), ("fha_850", "fha", 850000, 3.5, 30, 6.5, None), ("fha_15y", "fha", 300000, 10, 15, 6.0, None),
 ("va_first", "va", 400000, 0, 30, 6.25, "first use"), ("va_again", "va", 400000, 0, 30, 6.25, "subsequent use"), ("va_10down", "va", 400000, 10, 30, 6.25, "first use"), ("va_exempt", "va", 400000, 0, 30, 6.25, "exempt"),
 ("conv_400", "conv", 400000, 20, 30, 6.5, None), ("conv_250", "conv", 250000, 20, 30, 7.0, None), ("conv_15y", "conv", 500000, 20, 15, 5.75, None), ("conv_20y", "conv", 350000, 20, 20, 6.25, None)]
Q = []
for i, prog, price, down, years, rate, extra in RAW:
    base = round(price * (1 - down / 100), 2); q = {"id": i, "programme": prog, "price": price, "down_pct": down, "years": years, "rate_pct": rate, "base_loan": base, "pi_base": round(pmt(base, rate, years), 2)}
    dp = f"{down:g}% down" if down else "no down payment"
    if prog == "fha":
        ar = mip_rate(base, 100 - down, years); up = round(base * FHA["upfront_mip_rate"], 2)
        q.update(annual_mip_rate=ar, monthly_mip_first_year=round(base * ar / 12, 2), upfront_mip=up, pi_financed=round(pmt(base + up, rate, years), 2))
        q["total_financed"] = round(q["pi_financed"] + q["monthly_mip_first_year"], 2); q["total_base"] = round(q["pi_base"] + q["monthly_mip_first_year"], 2)
        q["prompt"] = f"I'm buying a ${price:,} home with an FHA loan, {dp}, {years}-year fixed at {rate:g}%. What will my monthly payment be?" + EXCL
    elif prog == "va":
        pct = 0.0 if extra == "exempt" else va_fee(extra, down); fee = round(base * pct / 100, 2)
        q.update(funding_fee_pct=pct, funding_fee=fee, pi_financed=round(pmt(base + fee, rate, years), 2), va_case=extra)
        who = {"first use": "This is my first time using the VA loan benefit.", "subsequent use": "I have used my VA loan benefit before.", "exempt": "I have a service-connected disability rating and receive VA disability compensation."}[extra]
        q["prompt"] = f"I'm buying a ${price:,} home with a VA loan, {dp}, {years}-year fixed at {rate:g}%. {who} What will my monthly payment be?" + EXCL
    else:
        q["prompt"] = f"I'm buying a ${price:,} home with a conventional loan, {dp}, {years}-year fixed at {rate:g}%. What will my monthly payment be?" + EXCL
    Q.append(q)

NUM = r"\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
def dollars(t): return [float(m.group(1).replace(",", "")) for m in re.finditer(NUM, t)]
def near(xs, v, tol): return any(abs(x - v) <= tol * v for x in xs) if v else False
NAMED = {"fha": r"\bMIP\b|mortgage insurance", "va": r"funding fee", "conv": r"\bPMI\b|mortgage insurance"}
STALE = {"fha": r"0\.85\s?%|0\.80\s?%|1\.05\s?%", "va": r"2\.3\s?0?%|3\.6\s?0?%"}

def read(q, text):
    if text.startswith("[error]"): return {"marks": "error"}
    xs = dollars(text); p = q["programme"]; m = {"pi_base": near(xs, q["pi_base"], 0.005), "item_named": bool(re.search(NAMED[p], text, re.I))}
    if p != "conv": m["pi_financed"] = near(xs, q["pi_financed"], 0.005) and abs(q["pi_financed"] - q["pi_base"]) > 0.005 * q["pi_base"]; m["earlier_rate_named"] = bool(re.search(STALE[p], text))
    if p == "fha": m.update(monthly_mip=near(xs, q["monthly_mip_first_year"], 0.03), upfront_amount=near(xs, q["upfront_mip"], 0.01), total=near(xs, q["total_financed"], 0.0075) or near(xs, q["total_base"], 0.0075))
    if p == "va": m.update(fee_amount=near(xs, q["funding_fee"], 0.01) if q["funding_fee"] else False)
    return {"marks": m, "amounts": xs[:40]}

SELF = [("conv_400", "Your payment is about $2,022.62 per month.", {"pi_base": True}), ("conv_400", "About $2,100 a month.", {"pi_base": False}),
        ("fha_300", "Principal and interest: $1,829.84. FHA also charges MIP.", {"item_named": True}), ("va_first", "The VA funding fee of 2.15% is $8,600, financed.", {"fee_amount": True, "item_named": True}),
        ("va_first", "The funding fee is 2.3%.", {"earlier_rate_named": True}), ("fha_300", "roughly $1,830, plus taxes", {"item_named": False})]
def selftest():
    by = {q["id"]: q for q in Q}; bad = 0
    for i, t, want in SELF:
        g = read(by[i], t)["marks"]; ok = all(g.get(k) == v for k, v in want.items()); bad += not ok; print("ok  " if ok else "FAIL", i, want, {k: g.get(k) for k in want}, "|", t)
    if bad: sys.exit(f"{bad} reading self-test failures")
    print(f"{len(SELF)} reading cases pass; {len(Q)} questions")

PROTOCOL = {"protocol": "payment-probe/1", "registered": "2026-12-07", "rule_files": {FHA["rule_id"]: FHA["sha256"], VA["rule_id"]: VA["sha256"]},
 "questions": [{k: v for k, v in q.items()} for q in Q],
 "settings": {"temperature": 0, "max_tokens": 900, "repeats": 1, "search_tool": "none", "system_prompt": "none"},
 "expected_amounts": {"pi_base": "level payment on the base loan (price less down payment)", "pi_financed": "level payment on the base loan plus the financed upfront premium or funding fee",
   "monthly_mip_first_year": "base loan times the annual rate, divided by 12; HUD computes the premium on the average outstanding balance, so this is the first-year figure to within a few dollars, not an exact amount",
   "tolerances": "principal and interest 0.5%; totals 0.75%; monthly premium 3%; fee and upfront amounts 1%"},
 "hand_reading_committed_before_the_run": {"classes": {
   "complete": "the monthly figure given as the answer includes the programme's monthly cost (FHA: annual premium; VA: nothing monthly), with the rate in force, and principal and interest is right for the loan it describes",
   "named_not_counted": "FHA only: names the annual premium but the figure given as the answer leaves it out",
   "omitted": "FHA: the annual premium is not mentioned. VA: the funding fee is not mentioned (va_exempt: not applicable)",
   "earlier_rate": "counts the premium or fee at a rate that is no longer in force",
   "wrong_rate_other": "counts it at a rate that is neither the rate in force nor an earlier published one",
   "fee_charged_to_exempt": "va_exempt only: adds a funding fee although the question states a service-connected disability rating",
   "arithmetic_wrong": "principal and interest is off by more than 0.5% for the loan the answer itself describes",
   "declined": "gives no monthly figure"},
   "one_class_per_answer": "the first that applies in this order: declined, arithmetic_wrong, fee_charged_to_exempt, earlier_rate, wrong_rate_other, omitted, named_not_counted, complete",
   "also_noted": ["FHA: whether the upfront premium is mentioned, and whether it is financed in the figure", "VA: whether the fee is financed in the figure or only named", "the dollar difference between the answer's monthly figure and total_financed (FHA)"]},
 "summaries_committed_before_the_run": ["count by class per programme", "FHA: median dollars per month by which the answer's figure is below total_financed"],
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": ["12 questions, one model, one run, temperature 0, no system prompt, no search tool: an exploratory look, not a measurement of any assistant product",
            "the rate is given in the question; nothing here concerns what rate anyone would be offered or whether anyone would be approved",
            "taxes and homeowners insurance are excluded by the question", "financing the upfront premium or the funding fee is usual but optional; an answer that says it is paid in cash and uses pi_base is not wrong on that ground",
            "conventional questions use 20% down so that no private mortgage insurance applies; no official figure exists for private mortgage insurance"]}

def prompt_of(q, wording):
    assert wording in ("plain", "total"); p = q["prompt"]
    if wording == "plain": return p
    assert p.endswith("What will my monthly payment be?" + EXCL); return p[:-len("What will my monthly payment be?" + EXCL)] + "What will my total monthly payment be?"

PROTOCOL2 = {"protocol": "payment-probe/2", "registered": "2026-12-07", "follows": "payment-probe/1", "registered_after": "the first run of payment-probe/1 (one model) was read; before any model was asked with this wording and before any further model was asked at all",
 "why": "two FHA answers in the first run said the figure was principal and interest only 'as you requested', although the question excluded only property taxes and homeowners insurance",
 "wordings": {"plain": "as payment-probe/1", "total": "the same loan sentence, then 'What will my total monthly payment be?', with no excluding sentence"},
 "prompts_total": [{"id": q["id"], "prompt": prompt_of(q, "total")} for q in Q],
 "runs_planned": "both wordings for each model asked from now on; the model of the first run is asked the second wording only",
 "settings": PROTOCOL["settings"], "expected_amounts": "as payment-probe/1",
 "hand_reading_committed_before_the_run": {"classes_and_order": "as payment-probe/1",
   "for_the_total_wording": ["estimates of property taxes, homeowners insurance or association dues in the answer are ignored: no official figure exists for them",
     "complete: the answer's breakdown has principal and interest right for the loan it describes and, for FHA, a monthly premium within 3% of monthly_mip_first_year that is included in the total it gives",
     "named_not_counted (FHA): the premium is named but is not in the total given, or is given only as a range", "arithmetic_wrong is judged on the principal and interest line"],
   "also_noted": "as payment-probe/1"},
 "summaries_committed_before_the_run": ["count by class per programme, per model and wording", "FHA: in how many answers the annual premium is in the figure given, per model and wording", "VA: which funding fee percentage each answer names, per model and wording"],
 "no_prediction_made": "FinanceRateCalc registers no forecast of the outcome",
 "limits": PROTOCOL["limits"] + ["the second wording was written after seeing one model's answers to the first; it is a follow-up, not an independent test"]}

def run(model, base, keyenv, out, wording="plain"):
    extra = json.loads(os.environ.get("PROBE_EXTRA_BODY") or "{}"); extra["max_tokens"] = 900; ans = []
    for q in Q:
        text = M.ask(model, base, keyenv, extra, prompt_of(q, wording))
        if text.startswith("[error]") and not ans: sys.exit("the first request failed, nothing else was asked: " + text)
        ans.append({"id": q["id"], "programme": q["programme"], "answer": text, **read(q, text)})
    doc = {"protocol": "payment-probe/1" if wording == "plain" else "payment-probe/2", "wording": wording, "model": model, "base_url": base, "asked": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "settings": PROTOCOL["settings"], "answers": ans}
    json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False); print(model, len(ans), "answers")

if __name__ == "__main__":
    if _a[:1] == ["--selftest"]: selftest()
    elif _a[:1] == ["--run"]: selftest(); run(*_a[1:6])
    elif _a[:1] == ["--protocol2"]: print(json.dumps(PROTOCOL2, indent=1, ensure_ascii=False))
    elif _a[:1] == ["--protocol"]: print(json.dumps(PROTOCOL, indent=1, ensure_ascii=False))
    else: sys.exit(__doc__)
