# URL X-RAY — Risk Scoring & Evidence Sufficiency Methodology

## 1. Evidence Sufficiency & Provider Failure Independence

External integrations (`RDAP`, `DNS`, `TLS`, `Threat Intelligence`, `AI Explanation`) track their statuses independently using explicit states:

- `FOUND`
- `NO_MATCH_FOUND`
- `UNAVAILABLE`
- `FAILED`
- `UNSUPPORTED`
- `NOT_PERFORMED`

**Core rules:**
1. A missing or failed provider (`UNAVAILABLE` / `FAILED`) is **never** reported as a clean result (`NO_MATCH_FOUND`), nor does it add risk points.
2. A scan is **not** automatically downgraded to `INSUFFICIENT_DATA` simply because one external provider (such as RDAP or Google Safe Browsing) is unavailable.
3. Evidence sufficiency is computed from the weighted coverage of collected signals (URL structure, redirect resolution, DNS, TLS, RDAP, threat intelligence). Partial outages adjust the separate `confidence` rating (`HIGH`, `MEDIUM`, `LOW`) and surface explicit limitation notices.
4. `INSUFFICIENT_DATA` is returned only when core network observation signals cannot establish a baseline for evaluation.

## 2. Classifications & Score Semantics

- **LOW OBSERVED RISK** (`0–24`): No significant threats identified by available checks. *Never equates to guaranteed safety.*
- **SUSPICIOUS** (`25–64`): One or more concerning indicators require verification through an independent trusted source.
- **HIGH RISK** (`65–100` or confirmed threat match): Strong evidence of malicious activity or confirmed threat match.
- **INSUFFICIENT DATA** (`null` score): Available information does not support a reliable assessment.

Valid HTTPS/TLS never reduces the risk score, and a newly registered domain alone never causes `HIGH RISK`.
