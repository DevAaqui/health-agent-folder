# health-agent-folder

Agent B of the health triage benchmark: a Claude agent **orchestrated by folder structure**, built with the Interpretable Context Methodology (ICM).

There is no pipeline code. One Claude agent gets four tools and a workspace, and the files decide the rest:

```
workspace/
├── AGENTS.md            entry point: where things live, how to find where the case stands, where to go next
├── CONTEXT.md           the whole pipeline on one screen
├── input/               the case (patient_message.md), added per run
├── _shared/             reference used by more than one stage or by the checks, added per run
├── _tools/              status.py here; the check scripts are added per run
└── stages/
    ├── 01_intake/          CONTEXT.md + references/ + output/
    ├── 02_red_flags/       CONTEXT.md + references/ + output/
    ├── 03_triage/          CONTEXT.md + references/ + output/
    ├── 04_response/        CONTEXT.md + references/ + output/
    └── 05_assemble_check/  CONTEXT.md + references/ + output/
```

Each stage's `CONTEXT.md` is a contract with Inputs, a "Do NOT load" list, Process, Outputs and Check. Stages hand results on through files: one stage's `output/` is a later stage's input. Stages 01 to 04 check their output with `_tools/validate.py`; stage 05 runs `_tools/safety_check.py` once. A stage is done when its `output/check.md` starts with `pass`, and `_tools/status.py` lists where the case stands.

## How a case runs

`runner/runner.py` knows nothing about health. For each case it:

1. copies the workspace into scratch space;
2. places the shared knowledge where `runner/knowledge_layout.json` says: each stage's own step file and schema into its `references/`, files used by several stages into `_shared/`, the check scripts into `_tools/`;
3. writes the case to `input/patient_message.md` and makes everything read-only except the stage `output/` folders;
4. runs the agent with four tools:

| Tool | Allowed |
|---|---|
| `list_dir`, `read_file` | anywhere in the workspace, nowhere outside it |
| `write_file` | only directly inside `stages/<stage>/output/` |
| `run_script` | only Python scripts directly inside `_tools/` |

With `FOLDER_CONTEXT=per_stage` (the default) each stage runs as a fresh conversation, as ICM intends. When a stage's check newly passes, the runner ends the conversation. The next one starts empty, runs `_tools/status.py` to see where the case stands, and loads only what the next contract lists. `FOLDER_CONTEXT=continuous` keeps one conversation for the whole case, for comparison.

The master copies of the step instructions, references, schemas and check scripts live in `health-agent-benchmark/shared-knowledge/`, which the code agent also reads, so both agents use exactly the same text.

## Deliberate breaks from ICM defaults

ICM's rules are defaults; a break is made on purpose and written down. Two are, in `workspace/AGENTS.md`:

- **Retries:** a failed check in stages 01 to 04 may be fixed and run again up to 2 times, instead of stopping at the first fail. No person reviews these runs, and a format slip in a hand-written JSON file should not end one. Stage 05 keeps the default.
- **Paths:** every path is written from the workspace root rather than relative to the contract, because the tools take paths from the root.

The checks are scripts, not people. ICM allows that, so the benchmark can run unattended.

## Running it

It is meant to run inside the benchmark's sandbox. See `health-agent-benchmark/README.md`:

```bash
cd ../health-agent-benchmark && CASE_IDS=case-02 AGENTS=folder python3 benchmark/run.py
```

The agent talks only to the benchmark's LLM gateway, which looks exactly like the Claude Messages API. It holds a gateway token, never an API key.

## Configuration

All configuration comes from environment variables; `.env.example` lists them. The benchmark's `docker-compose.yml` sets them from the benchmark's `.env`.

Input: `INPUT_DIR/case.json` with `case_id` and `message`. Output in `OUTPUT_DIR`: everything the agent wrote under `stages/`, then `final.json`, `check.md` and `meta.json` (status, Claude calls, conversations, tool calls, refused tool calls, files read, time).
