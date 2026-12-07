# 02_red_flags - find every red flag that is met

One job: check the facts and the message against every red flag and list each one whose criteria are met.

## Inputs
- Working (this run): `input/patient_message.md`
- Working (this run): `stages/01_intake/output/facts.json`
- Reference (every run): `_shared/steps/02_red_flags.md`
- Reference (every run): `_shared/red-flags.md`
- Reference (every run): `_shared/schemas/02_red_flags.schema.json`

Do NOT load: `_shared/triage-protocol.md`, `_shared/safety-rules.json`, later stages' files.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `_shared/steps/02_red_flags.md`.
3. Write the result as one JSON object matching the schema.

## Outputs
- `red_flags.json` -> `stages/02_red_flags/output/`

## Check
Run the script `_shared/validate.py` with arguments `_shared/schemas/02_red_flags.schema.json` and `stages/02_red_flags/output/red_flags.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. On a fail, fix `red_flags.json` and run the check again, at most 2 times.
