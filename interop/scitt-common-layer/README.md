# A third reading of the cti collision vector (4 December 2026)

On the SCITT list on 4 December 2026 Shady Ismail (TITAN Capital Forensics) published a vector in which two signed
statements carry the same `iss`, `sub` and `cti`, and Tiago Pinto reported reproducing it with his own reader.
This folder holds a third reading, made the same evening.

- File read: `vectors/open_issue_8_9_vectors.json` of
  `titan-capital-forensics/scitt-common-layer-interop` at commit `b39f802f40d9a663d7f6b8547baca46b0e632bdb`,
  8210 bytes, SHA-256 `e2ea74154bd1b63b03c6d0e19ed55b00df2caea1b02d0f32646a412b95e5cce8`. The file is not copied here.
- Reader: [`read_cti.py`](read_cti.py). Python standard library only: its own CBOR decoding, Sig_structure encoding and
  Ed25519 check, self-tested on RFC 8032 test 1. Written without looking at the repository's code or at Tiago Pinto's
  reader; none of the repository's code was run.
- Output as it came: [`run-2026-12-04.txt`](run-2026-12-04.txt). 19 of 19 checks. The two ToBeSigned digests are the two
  Tiago Pinto reported.

What it shows is what the two of them said: a reference by `cti` alone selects both statements; a digest of the
bytes that were signed selects one.

Why a site about official figures cares: its receipts are in the same position without anyone attacking anything. A
receipt names a claim and carries a short digest of the claim document. When an agency corrects a figure, the claim
keeps its name and the digest changes, so the name alone selects two statements, the superseded one and the current
one, and only the digest says which was meant. That is the ordinary case here, not an edge case.

Limits: one vector, one evening. The other parts of the file (outer framing, ES256, detached payloads) were not read.
