# 04_response - write the messages

One job: write the message to the person who wrote in and the summary for a clinician.

## Inputs
- Working (this run): `stages/01_intake/output/facts.json`
- Working (this run): `stages/02_red_flags/output/red_flags.json`
- Working (this run): `stages/03_triage/output/triage.json`
- Reference (every run): `stages/04_response/references/04_response.md`
- Reference (every run): `_shared/safety-rules.json`
- Reference (every run): `stages/04_response/references/04_response.schema.json`

Do NOT load: `input/patient_message.md`, `_shared/red-flags.md`, `_shared/output-schema.json`, other stages' `references/`.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `stages/04_response/references/04_response.md`.
3. Write the result as one JSON object matching the schema.

## Outputs
- `response.json` -> `stages/04_response/output/`

## Check
Run the script `_tools/validate.py` with arguments `stages/04_response/references/04_response.schema.json` and `stages/04_response/output/response.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. On a fail, fix `response.json` and run the check again, at most 2 times.
