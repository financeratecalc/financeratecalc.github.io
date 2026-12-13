# receipt-verify (Python)

Verify a [Receipt 1.0](https://financeratecalc.com/spec/receipt-1.0.md) claim receipt (`⟦PREFIX:id:value:hash8⟧`) against the publisher that issued it, without trusting the publisher's server. Standard library only, Python 3.8+. A port of the JavaScript verifier in `../receipt-verify`; on every claim document this repository publishes, both compute the same hashes (checked by `crosscheck.mjs`).

Not yet published to PyPI. Use it from this folder:

```python
from receipt_verify import verify
r = verify("⟦FRC:state-oh-2025:23.0%:34beae06⟧", manifest="https://financeratecalc.com/.well-known/receipt.json")
r["status"]  # "current" | "stale" | "hash-current-value-mismatch" | "unrecognized"
```

```sh
python3 receipt_verify.py '⟦FRC:state-oh-2025:23.0%:34beae06⟧'   # exit 0 only when current
```

Offline: pass `claim=` (the claim document) and `history=` (the hash-history object) and nothing is fetched.

| status | meaning |
| --- | --- |
| `current` | hash and quoted value match the publisher's current claim document |
| `hash-current-value-mismatch` | the hash is the publisher's, the quoted value is not: the quote was altered |
| `stale` | issued for an earlier value, since corrected |
| `unrecognized` | never issued as written: forged, mistyped or truncated |

A hash shows the claim block was not changed; it does not show the figure in it is right. That rests on the source the claim document names. MIT.
