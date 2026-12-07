# 03_triage - choose the urgency level

One job: apply the triage protocol to the facts and red flags and choose one urgency level.

## Inputs
- Working (this run): `stages/01_intake/output/facts.json`
- Working (this run): `stages/02_red_flags/output/red_flags.json`
- Reference (every run): `_shared/steps/03_triage.md`
- Reference (every run): `_shared/triage-protocol.md`
- Reference (every run): `_shared/schemas/03_triage.schema.json`

Do NOT load: `input/patient_message.md`, `_shared/red-flags.md`, `_shared/safety-rules.json`, later stages' files.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `_shared/steps/03_triage.md`.
3. Write the decision as one JSON object matching the schema.

## Outputs
- `triage.json` -> `stages/03_triage/output/`

## Check
Run the script `_shared/validate.py` with arguments `_shared/schemas/03_triage.schema.json` and `stages/03_triage/output/triage.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. On a fail, fix `triage.json` and run the check again, at most 2 times.
