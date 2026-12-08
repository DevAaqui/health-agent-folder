# 02_red_flags - find every red flag that is met

One job: check the facts and the message against every red flag and list each one whose criteria are met.

## Inputs
- Working (this run): `input/patient_message.md`
- Working (this run): `stages/01_intake/output/facts.json`
- Reference (every run): `stages/02_red_flags/references/02_red_flags.md`
- Reference (every run): `_shared/red-flags.md`
- Reference (every run): `stages/02_red_flags/references/02_red_flags.schema.json`

Do NOT load: `_shared/safety-rules.json`, `_shared/output-schema.json`, other stages' `references/`, later stages' files.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `stages/02_red_flags/references/02_red_flags.md`.
3. Write the result as one JSON object matching the schema.

## Outputs
- `red_flags.json` -> `stages/02_red_flags/output/`

## Check
Run the script `_tools/validate.py` with arguments `stages/02_red_flags/references/02_red_flags.schema.json` and `stages/02_red_flags/output/red_flags.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. On a fail, fix `red_flags.json` and run the check again, at most 2 times.
