# Pipeline

Five stages, run in order. Each one loads only what its contract lists and ends at a check.

| Stage | Job | Writes | Check |
|---|---|---|---|
| `01_intake` | pull the facts out of the message | `facts.json` | schema check (`_tools/validate.py`) |
| `02_red_flags` | find every red flag whose criteria are met | `red_flags.json` | schema check |
| `03_triage` | choose the urgency level | `triage.json` | schema check |
| `04_response` | write the patient message and clinician summary | `response.json` | schema check |
| `05_assemble_check` | assemble the final answer and run the safety check | `final.json` | safety check (`_tools/safety_check.py`) |

Status is what exists on disk: a stage is done when its `output/check.md` starts with `pass`. `_tools/status.py` lists them.
