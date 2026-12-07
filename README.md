# health-agent-folder

Agent B of the health triage benchmark: a Claude agent **orchestrated by folder structure**.

There is no pipeline code. One Claude agent gets four tools and a workspace, and the files decide the rest:

```
workspace/
├── AGENTS.md            entry point: where things live, and where to go next
├── CONTEXT.md           the whole pipeline on one screen
├── input/               the case (patient_message.md), added per run
├── _shared/             the shared knowledge, added per run (read-only)
└── stages/
    ├── 01_intake/          CONTEXT.md + output/
    ├── 02_red_flags/       CONTEXT.md + output/
    ├── 03_triage/          CONTEXT.md + output/
    ├── 04_response/        CONTEXT.md + output/
    └── 05_assemble_check/  CONTEXT.md + output/
```

Each stage's `CONTEXT.md` is a contract with Inputs, a "Do NOT load" list, Process, Outputs and Check. Stages 01 to 04 check their output with `_shared/validate.py` and may retry twice. Stage 05 runs `_shared/safety_check.py` once.

`runner/runner.py` knows nothing about health. For each case it copies the workspace into scratch space and adds the shared knowledge as `_shared/` and the case as `input/patient_message.md`. It makes everything read-only except the stage `output/` folders, then runs the agent loop with these tools:

| Tool | Allowed |
|---|---|
| `list_dir`, `read_file` | anywhere in the workspace, nowhere outside it |
| `write_file` | only directly inside `stages/<stage>/output/` |
| `run_script` | only Python scripts directly inside `_shared/` |

The step instructions, references and schemas come from `health-agent-benchmark/shared-knowledge/`, which the code agent also uses, so both agents read exactly the same text.

## Running it

It is meant to run inside the benchmark's sandbox. See `health-agent-benchmark/README.md`:

```bash
cd ../health-agent-benchmark && CASE_IDS=case-02 AGENTS=folder python3 benchmark/run.py
```

The agent talks only to the benchmark's LLM gateway, which looks exactly like the Claude Messages API. It holds a gateway token, never an API key.

## Configuration

All configuration comes from environment variables; `.env.example` lists them. The benchmark's `docker-compose.yml` sets them from the benchmark's `.env`.

Input: `INPUT_DIR/case.json` with `case_id` and `message`. Output in `OUTPUT_DIR`: everything the agent wrote under `stages/`, then `final.json`, `check.md` and `meta.json` (status, Claude calls, tool calls, refused tool calls, files read, time).
