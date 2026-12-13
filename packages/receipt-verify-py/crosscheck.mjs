// Cross-check: the Python port must hash every published claim document exactly as the JavaScript verifier does.
import { readdirSync, readFileSync } from "fs"; import { execFileSync } from "child_process";
import { HASH_RULES } from "../receipt-verify/index.mjs";
const dir = new URL("../../claims/", import.meta.url).pathname;
const files = readdirSync(dir).filter(f => f.endsWith(".json") && !f.endsWith(".contract.json") && f !== "index.json");
const js = {};
for (const f of files) { const d = JSON.parse(readFileSync(dir + f, "utf8")); if (!d.claim || typeof d.claim !== "object") continue;
  js[f] = { jcs: await HASH_RULES["jcs-sha256-8"](d.claim), legacy: await HASH_RULES["frc-0.1"](d.claim), doc: d.hash8 || null }; }
const py = JSON.parse(execFileSync("python3", ["-c", `
import json,sys,os; sys.path.insert(0, os.path.dirname(os.path.abspath(${JSON.stringify(new URL(".", import.meta.url).pathname + "x")})))
from receipt_verify import HASH_RULES
out={}
for f in json.loads(sys.stdin.read()):
    d=json.load(open(os.path.join(${JSON.stringify(dir)}, f)))
    out[f]={"jcs":HASH_RULES["jcs-sha256-8"](d["claim"]),"legacy":HASH_RULES["frc-0.1"](d["claim"])}
print(json.dumps(out))`], { input: JSON.stringify(Object.keys(js)), maxBuffer: 1 << 26 }).toString());
let n = 0, bad = 0, docMatch = 0;
for (const f of Object.keys(js)) { n++; if (js[f].jcs !== py[f].jcs || js[f].legacy !== py[f].legacy) { bad++; if (bad < 5) console.log("MISMATCH", f, js[f], py[f]); }
  if (js[f].doc && js[f].doc === py[f].jcs) docMatch++; }
console.log(`claim documents: ${n}; python == javascript on both rules: ${n - bad}; python jcs == document hash8: ${docMatch}`);
if (bad) process.exit(1);
