# Health triage workspace

Turns one patient message into a checked triage decision. One case per run; the answer leaves as `stages/05_assemble_check/output/final.json`.

## Where things live

| Path | What it holds |
|---|---|
| `input/` | the case: `patient_message.md` (read-only) |
| `stages/` | the pipeline in order; each stage has a `CONTEXT.md` contract and an `output/` folder |
| `_shared/` | reference that never changes between runs: protocol, red flags, schemas, step instructions, check scripts (read-only) |
| `CONTEXT.md` | the whole pipeline on one screen |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| a new case is in `input/` | `stages/01_intake/CONTEXT.md` | that stage's check |
| a stage's `output/check.md` starts with `pass` | the next numbered stage's `CONTEXT.md` | that stage's check |
| a stage check still fails after its retries | stop and report the stage and the reason | — |
| `stages/05_assemble_check/output/check.md` exists | stop and reply with its first line | — |

## Rules

- Work through the stages in number order. Open each stage's `CONTEXT.md` first and load only what it lists under Inputs.
- All paths in this workspace are written from the workspace root.
- Write only into the current stage's `output/` folder.
- Nothing moves to the next stage until the last one's check passes.
