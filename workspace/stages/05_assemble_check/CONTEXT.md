# 05_assemble_check - assemble the answer and run the safety check

One job: put the final answer together from stages 01-04 and run the safety check on it.

## Inputs
- Working (this run): `input/patient_message.md` (for the case ID only)
- Working (this run): `stages/02_red_flags/output/red_flags.json`
- Working (this run): `stages/03_triage/output/triage.json`
- Working (this run): `stages/04_response/output/response.json`
- Reference (every run): `stages/05_assemble_check/references/05_assemble_check.md`
- Reference (every run): `_shared/output-schema.json`

Do NOT load: `_shared/red-flags.md`, `_shared/safety-rules.json`, other stages' `references/`.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `stages/05_assemble_check/references/05_assemble_check.md`.
3. Write `final.json`, then run the check once. Do not change `final.json` after the check.

## Outputs
- `final.json` -> `stages/05_assemble_check/output/`

## Check
Run the script `_tools/safety_check.py` with the argument `stages/05_assemble_check/output/final.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. A fail ends the run: it is recorded, not fixed.
