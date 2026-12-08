# 01_intake - pull the facts out of the message

One job: turn the patient message into structured facts. No urgency decisions here.

## Inputs
- Working (this run): `input/patient_message.md`
- Reference (every run): `stages/01_intake/references/01_intake.md`
- Reference (every run): `stages/01_intake/references/01_intake.schema.json`

Do NOT load: `_shared/`, other stages' `references/` and `output/` folders.

## Process
1. If an input is missing or empty, stop and say which.
2. Follow `stages/01_intake/references/01_intake.md`.
3. Write the facts as one JSON object matching the schema.

## Outputs
- `facts.json` -> `stages/01_intake/output/`

## Check
Run the script `_tools/validate.py` with arguments `stages/01_intake/references/01_intake.schema.json` and `stages/01_intake/output/facts.json`. It writes `check.md` beside the output; the first line is `pass` or `fail: <why>`. On a fail, fix `facts.json` and run the check again, at most 2 times.
