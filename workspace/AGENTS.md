# Health triage workspace

Turns one patient message into a checked triage decision. One case per run; the answer leaves as `stages/05_assemble_check/output/final.json`.

## Where things live

| Path | What it holds |
|---|---|
| `input/` | the case: `patient_message.md` (read-only) |
| `stages/` | the pipeline in order; each stage has a `CONTEXT.md` contract, its own `references/` and an `output/` folder |
| `_shared/` | reference used by more than one stage or by the checks (read-only) |
| `_tools/` | the scripts stages run: the checks and `status.py` |
| `CONTEXT.md` | the whole pipeline on one screen |

## Find where the case stands

Run `_tools/status.py`. It lists each stage with the first line of its `output/check.md`.

## Route by what is on disk

| If | Go to |
|---|---|
| no stage's check starts with `pass` | `stages/01_intake/CONTEXT.md` |
| the highest stage whose check starts with `pass` is stage NN | the next numbered stage's `CONTEXT.md` |
| a stage check still fails after its retries | stop and report the stage and the reason |
| `stages/05_assemble_check/output/check.md` exists | stop and reply with its first line |

## Rules

- Work through the stages in number order. Open each stage's `CONTEXT.md` first and load only what it lists under Inputs.
- Write only into the current stage's `output/` folder.
- Nothing moves to the next stage until the last one's check passes.

## Deliberate breaks from ICM defaults

- **Retries.** A failed check in stages 01-04 may be fixed and run again up to 2 times, instead of stopping at the first fail. No person reviews these runs, and a format slip in a hand-written JSON file should not end one. Stage 05 keeps the default: its check runs once and a fail is recorded, not fixed.
- **Paths.** Every path is written from the workspace root, such as `stages/02_red_flags/output/red_flags.json`, not relative to the contract. The tools take paths from the root, so one form everywhere avoids mistakes.
