"""Held by a checker of draft-wright-verdict-record-04: the format rules of the FinanceRateCalc rule bundle and the
sentence-check rule, bound to a released implementation by its rule name (-04 Section 1.3).

Written for the reference checker of github.com/diggertydog/verdict-record-test-vectors (vrcheck.py, commit ef6be3d):

    python3 vrcheck.py --hold <this file> <vector.json>

Sources. Format: https://financeratecalc.com/spec/rule-bundle-1.md. Rule: https://financeratecalc.com/spec/sentence-check-rule-1.md.
Implementation: impl/frc-mcp-1.63.0.js beside this file, the source of the FinanceRateCalc server at release 1.63.0. The
rule is held under one name only, the name that carries the SHA-256 of that file as this module computes it. The re-run
is rerun.mjs (Node 20 or later): it loads that source, answers its requests for rule files from the cited bundle and
answers every other request "not found". Nothing is read from the network.
"""
import decimal
import hashlib
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = "1.63.0"
SOURCE_PATH = os.path.join(HERE, "impl", "frc-mcp-%s.js" % TAG)
SOURCE_SHA256 = hashlib.sha256(open(SOURCE_PATH, "rb").read()).hexdigest()
RULE_BASE = "https://financeratecalc.com/spec/sentence-check-rule-1.md"
FORMAT = "https://financeratecalc.com/spec/rule-bundle-1.md"

SOURCE = {"format": FORMAT, "rule": RULE_BASE, "implementation": "impl/frc-mcp-%s.js" % TAG, "tag": TAG,
          "sha256": SOURCE_SHA256, "rerun": "rerun.mjs",
          "repository": "https://github.com/financeratecalc/financeratecalc.github.io/tree/main/interop/verdict-record"}


def _no_dupes(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError("duplicate member " + k)
        seen[k] = v
    return seen


def _file_digest(rule_file):
    body = {k: v for k, v in rule_file.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


class RuleBundle:
    """spec/rule-bundle-1.md. An item parses when it is a JSON object with exactly the members format, index and files,
    format is "frc-rule-bundle/1", index.rules is an array and files is an object. It verifies when, for every entry of
    index.rules, files holds the member named by the path of the entry's url, that file's sha256 member equals the
    entry's, and both equal the digest of the file computed as the specification says. The format gives no time bound."""
    NAME = FORMAT

    @staticmethod
    def _load(b):
        return json.loads(b.decode("utf-8"), object_pairs_hook=_no_dupes)

    @staticmethod
    def parses(b, ctx):
        try:
            d = RuleBundle._load(b)
        except (ValueError, UnicodeDecodeError):
            return False
        return (isinstance(d, dict) and sorted(d) == ["files", "format", "index"] and d["format"] == "frc-rule-bundle/1"
                and isinstance(d["files"], dict) and isinstance(d["index"], dict) and isinstance(d["index"].get("rules"), list))

    @staticmethod
    def check_item(b, ctx):
        if not RuleBundle.parses(b, ctx):
            return False, "not a rule bundle", None
        d = RuleBundle._load(b)
        for e in d["index"]["rules"]:
            if not (isinstance(e, dict) and isinstance(e.get("url"), str) and isinstance(e.get("sha256"), str)):
                return False, "an index entry without url and sha256", None
            path = re.sub(r"^https?://[^/]+", "", e["url"])
            f = d["files"].get(path)
            if not isinstance(f, dict):
                return False, "no file for " + path, None
            if f.get("sha256") != e["sha256"] or _file_digest(f) != e["sha256"]:
                return False, "digest of " + path + " is not the one the index gives", None
        return True, None, None


def _plain(x):
    if isinstance(x, decimal.Decimal):
        return int(x) if x == x.to_integral_value() and "." not in str(x) and "E" not in str(x).upper() else float(x)
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_plain(v) for v in x]
    return x


class SentenceCheck:
    """spec/sentence-check-rule-1.md, run by release 1.63.0. Inputs: exactly as_of (string, YYYY-MM-DD), claim (object
    with exactly the member text, a string), rule_id (string) and tables (object: a parsed rule bundle). Another set of
    inputs, or an input of another type, is a FAIL of step 3. The rule reads numbers in tables as IEEE 754 binary64."""
    NAME = "%s;impl=%s;sha256=%s" % (RULE_BASE, TAG, SOURCE_SHA256)
    RAN = "implementation"
    IMPLEMENTATION = {"tag": TAG, "source_sha256": SOURCE_SHA256, "source": "impl/frc-mcp-%s.js" % TAG}

    @staticmethod
    def input_problems(values, names):
        if names != ["as_of", "claim", "rule_id", "tables"]:
            return ["the rule's inputs are exactly as_of, claim, rule_id and tables"]
        p = []
        if "as_of" in values and not (isinstance(values["as_of"], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", values["as_of"])):
            p.append("input as_of is not a string of the form YYYY-MM-DD")
        c = values.get("claim")
        if "claim" in values and not (isinstance(c, dict) and list(c) == ["text"] and isinstance(c["text"], str)):
            p.append("input claim is not an object with exactly the string member text")
        if "rule_id" in values and not isinstance(values["rule_id"], str):
            p.append("input rule_id is not a string")
        if "tables" in values and not isinstance(values["tables"], dict):
            p.append("input tables is not an object")
        return p

    @staticmethod
    def rerun(values, ctx):
        job = {"source": SOURCE_PATH, "tables": _plain(values["tables"]), "rule_id": values["rule_id"],
               "claim": values["claim"], "as_of": values["as_of"]}
        out = subprocess.run(["node", os.path.join(HERE, "rerun.mjs")], input=json.dumps(job, ensure_ascii=False).encode("utf-8"),
                             capture_output=True, timeout=120, check=True)
        return json.loads(out.stdout.decode("utf-8"))


FORMATS = (RuleBundle,)
RULES = (SentenceCheck,)
