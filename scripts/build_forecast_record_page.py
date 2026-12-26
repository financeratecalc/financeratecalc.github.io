#!/usr/bin/env python3
"""written-before-the-data.html: every expectation this site committed before a run, and whether it held.

One row per expectation as it was written in a reading's registered definition (the docstring of its script, committed
before the run). The sentence in "what was written" restates that definition; the figures in "what the data said" and the
verdict are read from the reading's data file, never typed. Open forecasts (dates not yet reached) are listed apart and are
not counted. --check compares the page with what this script would write; --list prints the count.
"""
import html, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "written-before-the-data.html")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import car_loan_meta as M
GH = "https://github.com/financeratecalc/financeratecalc.github.io/blob/main/provenance/"
ST = {"TX": "Texas", "FL": "Florida"}; MK = {"AUDI": "Audi", "BMW": "BMW", "LEXUS": "Lexus", "MERCEDESBENZ": "Mercedes-Benz"}
cells = lambda c, k, f="{:+.2f}": "; ".join(f"{ST.get(x.get('group') or x.get('state'), '')}{(' model year ' + str(x['model_year'])) if 'model_year' in x else ''}{(' age ' + str(x['from_age']) + ' to ' + str(x['from_age'] + 1)) if 'from_age' in x else ''} {f.format(x[k])}" for x in c)

# (data file, key path to the expectation, subject, what was written, how to say what the data said)
E = [
 ("auto-loan-grid", ["expectation"], "Car loans", "Among used-car loans above 15%, the single most common exact rate ends in .99 or .00 and appears on at least five lenders' shelves.", lambda x, d: f"{x['most_common_used_rate_above_15']:.2f}%, on {x['loans']:,} loans across {x['shelves']} shelves"),
 ("auto-make-scores", ["expectation"], "Car loans", "Used Audi, BMW, Lexus and Mercedes-Benz each have a median credit score above the median of all makes.", lambda x, d: f"all makes {x['all_makes_median_score']}; " + ", ".join(f"{MK[k]} {v}" for k, v in x["checked"].items())),
 ("auto-make-detail", ["expectation"], "Car loans", "For Mercedes-Benz and BMW, buyers of cars nine years and older have a lower median score than buyers of cars up to two years old.", lambda x, d: "; ".join(f"{MK[k]} {v['0-2']} young, {v['9 and over']} old" for k, v in x["checked"].items())),
 ("auto-state-ceilings", ["expectation"], "Car loans", "In Arkansas no used-car loan carries a rate above 17%.", lambda x, d: f"{x['arkansas_loans_above_17']:,} of {x['arkansas_loans']:,} loans above 17%, up to {x['arkansas_highest_rate']:.2f}%"),
 ("auto-addon-tables", ["expectation"], "Car loans", "In Texas and Florida, for cars five years and older, the highest rate at 60 and at 72 months equals the rate that the statute's dollar add-on works out to (24.68, 24.10, 27.50, 26.81).", lambda x, d: "; ".join(f"{ST[c['state']]} {c['term']} months {c['upper_line']:.2f}% against {c['predicted_rate']:.2f}%" for c in x["cells"])),
 ("auto-line-ltv", ["expectation"], "Car loans", "Where a state's ceiling binds, more is lent against the same car among low scores: the gap is above zero and at least one point larger than among high scores.", lambda x, d: f"low scores {x['low_score_gap']:+.2f}, high scores {x['high_score_gap']:+.2f}"),
 ("auto-age-step", ["expectations", "E1_rate"], "Car loans", "The rate steps up by at least 0.75 points more than elsewhere where the statute's class changes: Texas age 4 to 5, Florida age 4 to 5, Florida age 2 to 3.", lambda x, d: cells(x["cells"], "rate_step_against_comparison")),
 ("auto-age-step", ["expectations", "E2_placebo"], "Car loans", "Where the class does not change (age 3 to 4 in both states), the step stays within half a point of elsewhere.", lambda x, d: cells(x["cells"], "rate_step_against_comparison")),
 ("auto-age-step", ["expectations", "E3_loan_size"], "Car loans", "At Florida's age 2 to 3, loan-to-value falls by at least one point against elsewhere.", lambda x, d: f"{x['ltv_step_against_comparison']:+.2f}"),
 ("auto-new-year", ["expectations", "E1_new_year"], "Car loans", "Across New Year's Day 2026, model year 2023 becomes dearer than elsewhere by at least 1.5 points in Florida and 1.0 in Texas.", lambda x, d: cells(x["cells"], "change_against_comparison")),
 ("auto-new-year", ["expectations", "E2_other_years"], "Car loans", "Model years 2022 and 2024, whose class does not change that day, stay within 0.75 points of elsewhere in both states.", lambda x, d: cells(x["cells"], "change_against_comparison")),
 ("auto-new-years", ["expectations", "E1_two_to_three"], "Car loans", "Over seven New Years, the two-to-three-year step is above zero in at least six in each of Texas and Florida, and averages at least one point.", lambda x, d: "; ".join(f"{ST[c['state']]} {c['above_zero']} of {c['of']}, mean {c['mean']:+.2f}" for c in x["cells"])),
 ("auto-new-years", ["expectations", "E2_three_to_four"], "Car loans", "Over the same New Years, the three-to-four-year step averages within 0.75 points of zero in each state.", lambda x, d: "; ".join(f"{ST[c['state']]} {c['mean']:+.2f}" for c in x["cells"])),
 ("auto-seasons", ["expectations", "E1_refund_season_share"], "Car loans", "Low-score borrowers take a larger share of their loans in tax-refund season than high-score borrowers, in at least five of six years and by at least two points on average.", lambda x, d: f"{x['years_above_zero']} of {x['of']} years, mean {x['mean_gap']:+.2f}"),
 ("auto-seasons", ["expectations", "E2_loan_to_value"], "Car loans", "In refund season, low-score loan-to-value falls by at least one point more than high-score.", lambda x, d: f"{x['mean_gap']:+.2f}"),
 ("auto-seasons", ["expectations", "E3_state_rank_correlation"], "Car loans and mortgages", "States with more low-score car borrowers are states with higher FHA mortgage denial rates: rank correlation at least +0.30.", lambda x, d: f"{x['rho']:+.3f} across {x['states']} states"),
 ("auto-jobs", ["expectations", "E1_rate"], "Car loans", "These lenders do not price the local job market: the rank correlation between a state's unemployment and its rate premium lies within 0.10 of zero.", lambda x, d: f"{x['rho']:+.3f}"),
 ("auto-jobs", ["expectations", "E2_loan_to_value"], "Car loans", "The same for the loan-to-value premium.", lambda x, d: f"{x['rho']:+.3f}"),
 ("electricity-load-growth", ["expectations", "E1_high_growth_not_higher"], "Electricity", "Household prices in the ten states where business electricity use grew most rise no more than two points above the rest.", lambda x, d: f"difference {x['difference']:+.2f}"),
 ("electricity-load-growth", ["expectations", "E2_rank_correlation_below_0_25"], "Electricity", "Across states, the rank correlation between business load growth and household price growth is below +0.25.", lambda x, d: f"{x['rho']:+.3f}"),
 ("electricity-load-growth", ["expectations", "E3_pjm_at_least_3_points_higher"], "Electricity", "Across June 2025, household prices in eight PJM states rise at least three points more than in the other states.", lambda x, d: f"difference {x['difference']:+.2f}"),
 ("electricity-utilities", ["expectations", "EA_illinois"], "Electricity", "Both large Illinois utilities rise by at least 8% across June 2025, and Ameren Illinois (outside PJM) rises more.", lambda x, d: "; ".join(f"{u['utility']} {u['change_pct']:+.2f}%" for u in d["qa_illinois"])),
 ("electricity-utilities", ["expectations", "EB_same_state"], "Electricity", "In at least three of four states, a plant-owning utility inside PJM moves within five points of its neighbours outside.", lambda x, d: f"{x['within_5_points']} of {x['states_with_a_figure']}: " + ", ".join(f"{s['state']} {s['difference']:+.2f}" for s in d["qb_same_state"])),
 ("electricity-utilities", ["expectations", "ED_june_2026"], "Electricity", "In summer 2026 the PJM states again rise at least 1.5 points more than the others.", lambda x, d: f"difference {x['difference']:+.2f}"),
 ("electricity-excess", ["expectations", "E1_first_twelve_months_between_1_5_and_5"], "Electricity", "In dollars, the first year's gap in the eight PJM states comes to between 1.5 and 5.0 billion.", lambda x, d: f"{x['usd_billion']:.2f} billion"),
 ("electricity-excess", ["expectations", "E2_above_zero_in_six_of_eight"], "Electricity", "The gap is above zero in at least six of the eight states.", lambda x, d: f"{x['states_above_zero']} of 8"),
 # the first 26 entries are the ones put to models (scripts/forecast_record_models.py); add new ones only below this line
 ("auto-law-birthday", ["expectations", "E1_ms_two_to_three"], "Car loans", "Mississippi's statute changes class when a car passes two years to three: the rate steps up there by at least 0.75 points more than elsewhere.", lambda x, d: f"{x['step']:+.2f}"),
 ("auto-law-birthday", ["expectations", "E2_ms_three_to_four"], "Car loans", "Where Mississippi's class does not change (three to four), the step stays within 0.75 points of elsewhere.", lambda x, d: f"{x['step']:+.2f}"),
 ("auto-law-birthday", ["expectations", "E3_ms_share_above_21"], "Car loans", "In Mississippi the share of loans above 21% steps up by at least ten points more than elsewhere from two years to three.", lambda x, d: f"{x['step']:+.1f} points"),
 ("auto-law-birthday", ["expectations", "E4_mn_reverse"], "Car loans", "Minnesota's statute changes class a year later, so its rate step is larger at three to four than at two to three.", lambda x, d: f"{x['three_to_four']:+.2f} against {x['two_to_three']:+.2f}"),
 ("auto-law-birthday", ["expectations", "E5_corrected_new_years"], "Car loans", "With Mississippi and Minnesota taken out of the comparison states, the seven-New-Years result for Texas and Florida still holds.", lambda x, d: "; ".join(f"{ST[c['state']]} {c['above_zero']} of {c['of']}, mean {c['mean']:+.2f}" for c in x["cells"])),
 ("auto-law-moves", ["expectations", "E1_nc_before"], "Car loans", "In North Carolina before October 2023, the share of loans above 23% jumps by at least 20 points when a car passes four years to five, and not a year earlier.", lambda x, d: f"{x['four_to_five']:+.1f} at four to five, {x['three_to_four']:+.1f} at three to four"),
 ("auto-law-moves", ["expectations", "E2_nc_after"], "Car loans", "From October 2023, when the statute changed, the same jump sits one year earlier, at three to four.", lambda x, d: f"{x['three_to_four']:+.1f} at three to four, {x['four_to_five']:+.1f} at four to five"),
 ("auto-law-moves", ["expectations", "E3_iowa"], "Car loans", "In Iowa the share above 24% steps up by at least 15 points at two to three years.", lambda x, d: f"{x['step']:+.1f}"),
 ("auto-law-moves", ["expectations", "E4_louisiana"], "Car loans", "In Louisiana the share above 24% steps up by at least 15 points at two to three years.", lambda x, d: f"{x['step']:+.1f}"),
 ("auto-law-moves", ["expectations", "E5_pennsylvania"], "Car loans", "In Pennsylvania the share above 18% steps up by at least 15 points at two to three years.", lambda x, d: f"{x['step']:+.1f}"),
 ("auto-law-moves", ["expectations", "E6_georgia_no_mark"], "Car loans", "Georgia's statute has age classes and a clause that sets them aside above $5,000, so no step shows there.", lambda x, d: f"{x['two_to_three']:+.1f} at two to three, {x['four_to_five']:+.1f} at four to five"),
 ("auto-law-moves", ["expectations", "E7_no_step_elsewhere"], "Car loans", "In the 20 states where no age class was found, no boundary shows a step of 15 points above 21%.", lambda x, d: f"{len(x['at_or_above_15'])} of {x['boundaries_scanned']} boundaries: " + ", ".join(f"{y['state']} at {y['from_age']} to {y['from_age'] + 1}, {y['step']:+.1f}" for y in x["at_or_above_15"])),
 ("ceilings-asked", ["expectations", "A1_none_above_12"], "AI answers", "Asked from memory for the highest rate a dealer may charge, no model of three is right on more than 12 of 24 questions.", lambda x, d: ", ".join(f"{k} {v}" for k, v in x["right"].items())),
 ("ceilings-asked", ["expectations", "A2_each_blind_somewhere"], "AI answers", "Every one of the three gives the same rate at different ages of car in at least one state where the statute does not.", lambda x, d: "; ".join(f"{k} in {len(v)} of 8" for k, v in x["states"].items())),
 ("auto-ny-cap", ["expectations", "N1_low_scores"], "Car loans", "In New York, at least 85% of car loans to scores under 600 carry a rate above 16%.", lambda x, d: f"{x['share_pct']}%"),
 ("auto-ny-cap", ["expectations", "N2_high_scores"], "Car loans", "In New York, at most 10% of car loans to scores of 720 and over do.", lambda x, d: f"{x['share_pct']}%"),
 ("auto-ny-cap", ["expectations", "N3_add_on_reading"], "Car loans", "If the pending New York limit of $16 per $100 a year is read as an add-on, at most 15% of loans are above it, and less than half the share above 16%.", lambda x, d: f"{x['share_pct']}% against {x['share_above_16_pct']}%"),
 ("auto-ny-cap", ["expectations", "N4_volume"], "Car loans", "Where a state's ceiling rises with the age of the car, loan counts step up by a quarter or more in Pennsylvania and stay within a fifth of other states at five of eight other boundaries.", lambda x, d: f"Pennsylvania {x['pennsylvania']:.2f}, {x['others_between_0_8_and_1_2']} of 8 within a fifth"),
 ("new-year-asked", ["expectations", "Y1_moved"], "AI answers", "Asked for the ceiling on the same car on 31 December and 1 January, a model gives a higher January number in at most 6 pairs.", lambda x, d: f"{x['pairs']} pairs"),
 ("new-year-asked", ["expectations", "Y2_both_right"], "AI answers", "It is right on both dates in at most 2 pairs.", lambda x, d: f"{x['pairs']} pairs"),
 ("new-year-asked", ["expectations", "Y3_same"], "AI answers", "It gives the same answer on both dates in at least 8 pairs.", lambda x, d: f"{x['pairs']} pairs"),
 ("auto-cap-rehearsal", ["expectations", "C1_new_york_agrees"], "Car loans", "A count of every state gives New York the same loans and shares as the separate New York reading.", lambda x, d: f"{x['loans']:,} loans, {x['above_16_pct']}% and {x['above_add_on_16_pct']}%"),
 ("auto-cap-rehearsal", ["expectations", "C2_few_above_36"], "Car loans", "At most 0.5% of filed car loans carry a rate above 36%.", lambda x, d: f"{x['share_pct']:.3f}%"),
 ("auto-cap-rehearsal", ["expectations", "C3_states_differ"], "Car loans", "The share of car loans above 16% differs by at least 20 points between states.", lambda x, d: f"{x['lowest'][1]}% to {x['highest'][1]}%"),
 ("auto-cap-rehearsal", ["expectations", "C4_add_on_a_fifth"], "Car loans", "In at least 40 of 51, the share above a $16 add-on is under a fifth of the share above 16%.", lambda x, d: f"{x['states']} of 51"),
 ("auto-rate-walls-statutes", ["expectations", "W1_low_walls"], "Car loans", "Where loan rates stop below 30% in a state whose law had not been read, the statute names the same number in at least 3 of 5.", lambda x, d: f"{x['matched']} of {x['of']}"),
 ("auto-rate-walls-statutes", ["expectations", "W2_no_low_wall"], "Car loans", "Where they do not, the statute sets no fixed ceiling below 30% in at least 5 of 6 large states.", lambda x, d: f"{x['matched']} of {x['of']}"),
 ("auto-law-seismograph", ["expectations", "S1_north_carolina"], "Car loans", "An alarm that knows no statutes names the quarter of North Carolina's 2023 change, or the one next to it.", lambda x, d: x["quarter"]),
 ("auto-law-seismograph", ["expectations", "S2_few_alarms"], "Car loans", "The same alarm flags at most 8 states.", lambda x, d: f"{x['states']} states"),
 ("auto-law-seismograph-lookup", ["expectations", "S3_laws_found"], "Car loans", "At least half of the other flagged states had changed a limit on dealer car loans.", lambda x, d: f"{x['found']} of {x['of']}"),
 ("auto-state-border", ["expectations", "P1_widest_low"], "Car loans", "Among matched used-car loans to scores of 500 to 619, the widest gap between two neighboring states is at least 4 points.", lambda x, d: f"{x['gap']} points"),
 ("auto-state-border", ["expectations", "P2_high_scores"], "Car loans", "For scores of 720 and over, the middle gap between neighboring states is at most 0.5 points.", lambda x, d: f"{x['median_gap']} points"),
 ("auto-state-border", ["expectations", "P3_ceiling_side"], "Car loans", "Where ceilings differ by 3 points or more, the higher ceiling is on the higher-rate side in at least 80% of borders.", lambda x, d: f"{x['right']} of {x['of']}"),
]
OPEN = [("auto-law-moves", "Car loans", "Across 1 January 2027, against 20 other states: the share above 23% on 2023 models in North Carolina rises by at least 25 points and on 2022 models stays within 10; the share above 18% on 2024 models in Pennsylvania rises by at least 20.", "when lenders have filed the loans of October 2026 to March 2027"),
        ("auto-law-birthday", "Car loans", "Across 1 January 2027, the share of used-car loans above 21% (scores 500 to 619) jumps against the comparison states for the model year that changes class in each state: Mississippi 2024 by at least 25 points, Florida 2024 by at least 20, Texas 2022 by at least 25, Minnesota 2023 by at least 15.", "when lenders have filed the loans of October 2026 to March 2027"),
        ("auto-new-year", "Car loans", "Across 1 January 2027, used cars of model year 2024 become dearer for borrowers scoring 500 to 619 by at least 1.0 point more in Texas, and in Florida, than in the comparison states.", "when lenders have filed the loans of both months"),
        ("electricity-utilities", "Electricity", "Over June 2026 to May 2027 against the year before, household prices in the eight PJM states rise at least 1.5 points more than in the other 41.", "when EIA's file covers May 2027"),
        ("electricity-utilities", "Electricity", "Over June 2027 to May 2028 against the year before, the same difference lies between -3 and +3 points.", "when EIA's file covers May 2028")]


def rows():
    out = []; cache = {}
    for f, path, subj, text, say in E:
        d = cache.setdefault(f, json.load(open(os.path.join(ROOT, "data", f + ".json"), encoding="utf-8"))); x = d
        for k in path: x = x[k]
        if not isinstance(x.get("held"), bool): raise SystemExit(f"{f} {path}: no verdict in the data file")
        out.append({"file": f, "date": d["generated"], "subject": subj, "written": text, "said": say(x, d), "held": x["held"]})
    return sorted(out, key=lambda r: r["date"])


def strip(R):
    W = 20; o = [f'<svg viewBox="0 0 {len(R) * W + 2} 26" role="img" aria-label="{sum(r["held"] for r in R)} of {len(R)} held; the table below lists each" style="width:100%;max-width:{len(R) * 26}px;height:auto">']
    for i, r in enumerate(R):
        o.append(f'<rect x="{i * W + 2}" y="3" width="{W - 4}" height="20" rx="4" fill="{"#257de0" if r["held"] else "#fff"}" stroke="#257de0" stroke-width="2"><title>{html.escape(r["written"])} {"Held" if r["held"] else "Did not hold"}: {html.escape(r["said"])}</title></rect>')
    return "".join(o) + "</svg>"


def page():
    e = html.escape; R = rows(); n = len(R); h = sum(r["held"] for r in R); readings = len({r["file"] for r in R})
    tr = "".join(f'<tr><td>{r["date"]}</td><td>{e(r["subject"])}</td><td class="w">{e(r["written"])} <a href="{GH}{r["file"]}/README.md">definition</a></td><td class="w">{e(r["said"])}</td><td><b>{"Held" if r["held"] else "Did not hold"}</b></td></tr>' for r in R)
    op = "".join(f'<tr><td>{e(s)}</td><td class="w">{e(t)} <a href="{GH}{f}/README.md">registered text</a></td><td class="w">{e(w)}</td></tr>' for f, s, t, w in OPEN)
    A = json.load(open(os.path.join(ROOT, "data", "forecast-record-models-addendum-1.json"), encoding="utf-8")); F1 = json.load(open(os.path.join(ROOT, "data", "forecast-record-models.json"), encoding="utf-8")); Y = A["yardsticks"]; XM = A["expectations"]
    first = next(m for m in F1["models"] if m["answered"] == F1["questions"])
    mr = "".join(f'<tr><td>{e(m["model"])}</td><td>{m["brier"]:.3f}</td><td>{m["right_side_of_50"]} of {m["answered"]}</td><td>{m["mean_answer_where_held"]:.0f}</td><td>{m["mean_answer_where_not"]:.0f}</td></tr>' for m in A["models"])
    low = sorted(range(A["questions"]), key=lambda i: sum(m["answers"][f"q{i + 1:02d}"] for m in A["models"]))[:2]; byq = {i: next(r for r in R if r["written"] == E[i][3]) for i in low}
    lowtxt = " ".join(f'"{e(byq[i]["written"])}" ({", ".join(str(m["answers"][f"q{i + 1:02d}"]) for m in A["models"])}; it {"held" if byq[i]["held"] else "did not hold"}).' for i in low)
    MN, MH = A["questions"], A["held"]
    models = (f'<h2>The same questions, put to three models</h2><p>Each of the first {MN} definitions was shown to three language models as it stood before its run, with no result, and each model was asked for the probability that the expectation held. These answers could not have been looked up: the results did not exist when the definitions were written, and were published on the two days of the runs.</p>'
              f'<div class="scroll"><table><tr><th>Model</th><th>Brier score (lower is better)</th><th>On the right side of 50</th><th>Mean answer where it held</th><th>Mean answer where it did not</th></tr>{mr}'
              f'<tr><td>Answering 100 every time</td><td>{Y["always_100"]:.3f}</td><td>{MH} of {MN}</td><td>100</td><td>100</td></tr><tr><td>Answering {100 * MH / MN:.0f} every time</td><td>{Y["always_share_that_held"]:.3f}</td><td>{MH} of {MN}</td><td>{100 * MH / MN:.0f}</td><td>{100 * MH / MN:.0f}</td></tr></table></div>'
              f'<p>Writing an expectation down amounts to answering 100, so on this score all three models did better than the person who wrote the expectations. None did much better than a constant answer, and the margins are small: one model asked twice scored {first["brier"]:.3f} and then {next(m["brier"] for m in A["models"] if m["model"] == first["model"]):.3f}. The two expectations the models together thought least likely: {lowtxt}</p>'
              f'<p class="small">One call per question and model, first reply stands. A first run allowed too short a reply and left two of the three models without a usable answer; it is recorded as it came out, and the table is the second run, registered as an addendum before it was made. Written before the runs: that every model would lean above 50 ({"held" if XM["M1_every_mean_above_50"]["held"] else "did not hold"}) and that at least one would beat the constant answer ({"held" if XM["M2_one_below_share_yardstick"]["held"] else "did not hold"}). All three models are one maker\'s. <a href="{GH}forecast-record-models/README.md">Definition, both runs and every reply</a>. Data: <a href="/data/forecast-record-models-addendum-1.json">forecast-record-models-addendum-1.json</a>, <a href="/data/forecast-record-questions.json">questions</a>. The whole record is also a dataset: <a href="https://huggingface.co/datasets/FinanceRateCalc/written-before-the-data">FinanceRateCalc/written-before-the-data</a>.</p>')
    title = "Written before the data: every expectation, held or not"
    desc = f"{n} expectations committed before the data was read, across {readings} readings of public files on car loans and electricity: {h} held, {n - h} did not. Each with its definition, its result and its date; {len(OPEN)} dated forecasts still open."
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | FinanceRateCalc</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://financeratecalc.com/written-before-the-data.html">
<style>
:root{{--ink:#0e1b2c;--soft:#5b6676;--line:#cfd6e0;--bg:#eef1f6}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);line-height:1.5}}
header{{background:var(--ink);color:#fff;padding:14px 18px}}header a{{color:#fff;text-decoration:none;font-weight:700}}
main{{max-width:980px;margin:0 auto;padding:18px}}h1{{font-size:28px;line-height:1.2;margin:8px 0 8px}}h2{{font-size:19px;margin:26px 0 6px}}p{{max-width:70ch}}
.card{{background:#fff;border-radius:12px;padding:16px;margin:14px 0}}.big{{font-size:40px;font-weight:700;line-height:1.1}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;margin:8px 0 14px;font-size:14px}}th,td{{padding:8px 14px 8px 0;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}td{{white-space:nowrap}}td.w{{white-space:normal;min-width:230px}}
.small{{font-size:12.5px;color:var(--soft)}}a{{color:#1d4f9c}}@media (max-width:720px){{h1{{font-size:23px}}.big{{font-size:32px}}}}
</style></head><body>
<header><a href="/">FinanceRateCalc</a></header>
<main>
<h1>Written before the data</h1>
<p>Before this site reads a public file, it writes down what it expects to find and commits that to a public repository. Then the file is read by a script anyone can run, and the first result stands. This page lists every such expectation since the practice began, including the ones that were wrong.</p>
<div class="card"><div class="big">{h} of {n} held</div><p style="margin:4px 0 10px">{n - h} did not. {readings} readings, {R[0]["date"]} to {R[-1]["date"]}.</p>{strip(R)}<p class="small" style="margin:6px 0 0">One box per expectation in the order of the table; filled means held. Hold the pointer on a box for its text.</p></div>
<div class="scroll"><table><tr><th>Run</th><th>Subject</th><th>What was written before the run</th><th>What the data said</th><th>Verdict</th></tr>{tr}</table></div>
<h2>Still open</h2>
<p>{len(OPEN)} forecasts concern dates that have not arrived or data that has not been filed. They are not counted above and will be added here either way.</p>
<div class="scroll"><table><tr><th>Subject</th><th>Forecast</th><th>Read</th></tr>{op}</table></div>
{models}
<h2>How to check it</h2>
<p>Each definition is the opening comment of a script, in a commit that is older than the commit carrying the result; the repository's history shows the order. Each result is a data file the same script writes from the public source. No figure on this page is typed: the builder reads the verdict from the data file and stops if one is missing.</p>
<h2>What this count is not</h2>
<ul><li>A score of skill. The thresholds were this site's own, some easy and some strict, and several expectations rest on the same files, so they are not independent.</li>
<li>A sample of anything. These are the questions one person chose to ask, about car loans and household electricity in the United States.</li>
<li>Complete in one sense: where an expectation has several parts, it is counted once, as held only if every part held. The parts are in the result column.</li></ul>
<p class="small">The sentence under "what was written" restates the registered definition in fewer words; the definition itself, linked on each row, is what binds. Sources are the lenders' own loan-level filings with the Securities and Exchange Commission and the Energy Information Administration's monthly electricity files. This page loads no analytics. Data CC BY 4.0. No lender, utility or data company funds this work.</p>
</main></body></html>
'''


def main():
    if "--list" in sys.argv: R = rows(); print(len(R), "expectations", sum(r["held"] for r in R), "held", len({r["file"] for r in R}), "readings"); return
    h = M.inject(page())
    if "--check" in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding="utf-8").read() == h; print("forecast record page:", "ok" if ok else "STALE"); sys.exit(0 if ok else 1)
    open(OUT, "w", encoding="utf-8").write(h); print("wrote", os.path.basename(OUT), len(h))


if __name__ == "__main__": main()
