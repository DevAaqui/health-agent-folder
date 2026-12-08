#!/usr/bin/env python3
"""Generic folder-workspace runner (Agent B of the benchmark).

It knows nothing about health. It copies the workspace into a scratch folder, places the shared
knowledge where knowledge_layout.json says, drops the case into input/, and lets Claude work
through the workspace with four tools: list_dir, read_file, write_file (only into
stages/*/output/) and run_script (only scripts in _tools/). The folders and the CONTEXT.md files
decide the order and what each step reads.

FOLDER_CONTEXT=per_stage (the default, as ICM intends): when a stage's check.md newly starts with
`pass`, the conversation ends and a fresh one begins. The agent then finds where the case stands
from the files on disk. FOLDER_CONTEXT=continuous keeps one conversation for the whole case.

Reads one case from INPUT_DIR/case.json and writes to OUTPUT_DIR:
    stages/<stage>/output/...    (everything the agent wrote)
    final.json, check.md         (the final answer and its safety check, if it got that far)
    meta.json                    (status, calls, conversations, tool calls, time)

All configuration comes from environment variables. See ../.env.example.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

import anthropic


def env(name):
    value = os.environ.get(name)
    if value is None or value == "":
        sys.exit(f"config error: environment variable {name} is not set")
    return value


GATEWAY_URL = env("GATEWAY_URL")
GATEWAY_TOKEN = env("GATEWAY_TOKEN")
MODEL = env("MODEL")
EFFORT = env("EFFORT")
MAX_TOKENS = int(env("MAX_TOKENS"))
PROMPT_CACHING = env("PROMPT_CACHING").lower() == "true"
REQUEST_TIMEOUT_S = float(env("REQUEST_TIMEOUT_S"))
MAX_RETRIES = int(env("MAX_RETRIES"))
MAX_TURNS = int(env("MAX_TURNS"))
MAX_READ_BYTES = int(env("MAX_READ_BYTES"))
SCRIPT_TIMEOUT_S = float(env("SCRIPT_TIMEOUT_S"))
FOLDER_CONTEXT = env("FOLDER_CONTEXT")
TEMPLATE = Path(env("WORKSPACE_TEMPLATE_DIR"))
KNOWLEDGE = Path(env("KNOWLEDGE_DIR"))
INPUT_DIR = Path(env("INPUT_DIR"))
OUTPUT_DIR = Path(env("OUTPUT_DIR"))
WORK = Path(env("WORK_DIR")).resolve()
RUN_ID = env("BENCH_RUN_ID")
ATTEMPT = env("BENCH_ATTEMPT")

if FOLDER_CONTEXT not in ("per_stage", "continuous"):
    sys.exit("config error: FOLDER_CONTEXT must be per_stage or continuous")

HERE = Path(__file__).parent
SYSTEM_PROMPT = (HERE / "system_prompt.md").read_text(encoding="utf-8")
LAYOUT = json.loads((HERE / "knowledge_layout.json").read_text(encoding="utf-8"))
TASK = "Work on the case in input/ using this workspace."

TOOLS = [
    {
        "name": "list_dir",
        "description": "List the files and folders at a path in the workspace. Folders end with '/'. Use '.' for the workspace root.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                         "required": ["path"], "additionalProperties": False},
    },
    {
        "name": "read_file",
        "description": "Read a text file from the workspace.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                         "required": ["path"], "additionalProperties": False},
    },
    {
        "name": "write_file",
        "description": "Write a text file. Only allowed inside a stage's output folder, e.g. stages/01_intake/output/facts.json. Replaces the file if it exists.",
        "strict": True,
        "input_schema": {"type": "object",
                         "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                         "required": ["path", "content"], "additionalProperties": False},
    },
    {
        "name": "run_script",
        "description": "Run a Python script from _tools/ with arguments, from the workspace root. Returns its exit code and output.",
        "strict": True,
        "input_schema": {"type": "object",
                         "properties": {"script": {"type": "string"},
                                        "args": {"type": "array", "items": {"type": "string"}}},
                         "required": ["script", "args"], "additionalProperties": False},
    },
]


class ToolError(Exception):
    pass


def inside(rel):
    """Resolve a workspace path and refuse anything outside the workspace."""
    path = (WORK / rel).resolve()
    if path != WORK and WORK not in path.parents:
        raise ToolError(f"{rel} is outside the workspace")
    return path


def is_stage_output(path):
    parts = path.relative_to(WORK).parts
    return len(parts) == 4 and parts[0] == "stages" and parts[2] == "output"


def tool_list_dir(path):
    target = inside(path)
    if not target.is_dir():
        raise ToolError(f"{path} is not a folder")
    entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name))
    return "\n".join(p.name + ("/" if p.is_dir() else "") for p in entries) or "(empty)"


def tool_read_file(path):
    target = inside(path)
    if not target.is_file():
        raise ToolError(f"{path} does not exist or is not a file")
    data = target.read_bytes()
    if len(data) > MAX_READ_BYTES:
        raise ToolError(f"{path} is larger than {MAX_READ_BYTES} bytes")
    return data.decode("utf-8", errors="replace")


def tool_write_file(path, content):
    target = inside(path)
    if not is_stage_output(target):
        raise ToolError("writing is only allowed directly inside stages/<stage>/output/")
    target.write_text(content, encoding="utf-8")
    return f"wrote {len(content.encode())} bytes to {path}"


def tool_run_script(script, args):
    target = inside(script)
    if target.parent != WORK / "_tools" or target.suffix != ".py" or not target.is_file():
        raise ToolError("only Python scripts directly inside _tools/ can be run")
    proc = subprocess.run(
        [sys.executable, str(target), *args], cwd=WORK, capture_output=True, text=True,
        timeout=SCRIPT_TIMEOUT_S, env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return f"exit code {proc.returncode}\n{proc.stdout}{proc.stderr}".strip()


HANDLERS = {"list_dir": tool_list_dir, "read_file": tool_read_file,
            "write_file": tool_write_file, "run_script": tool_run_script}


def prepare_workspace(case):
    """Fresh workspace for this case: template + knowledge placed per the layout + the case.
    Only the stage output/ folders stay writable."""
    skip = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    shutil.copytree(TEMPLATE, WORK, dirs_exist_ok=True, ignore=skip)
    for dest, source in LAYOUT.items():
        src = KNOWLEDGE / source
        if not src.is_file():
            sys.exit(f"config error: knowledge_layout.json names {source}, which is not in {KNOWLEDGE}")
        target = WORK / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
    (WORK / "input").mkdir(exist_ok=True)
    (WORK / "input" / "patient_message.md").write_text(
        f"# Patient message\n\nCase ID: {case['case_id']}\n\n{case['message']}\n", encoding="utf-8")
    for p in WORK.rglob(".gitkeep"):
        p.unlink()
    for p in sorted(WORK.rglob("*"), reverse=True):
        if p.is_dir() and p.name == "output" and p.parent.parent.name == "stages":
            continue
        p.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH | (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH if p.is_dir() else 0))
    WORK.chmod(0o555)


def stage_folders():
    return sorted(p for p in (WORK / "stages").iterdir() if p.is_dir())


def passed_stages():
    """Stages whose check.md starts with `pass`: the status ICM keeps on disk."""
    done = set()
    for stage in stage_folders():
        check = stage / "output" / "check.md"
        if check.is_file() and check.read_text(encoding="utf-8").startswith("pass"):
            done.add(stage.name)
    return done


def export_results(meta):
    for src in WORK.glob("stages/*/output/*"):
        dest = OUTPUT_DIR / src.relative_to(WORK)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    final_dir = stage_folders()[-1] / "output"
    for name in ("final.json", "check.md"):
        if (final_dir / name).is_file():
            shutil.copyfile(final_dir / name, OUTPUT_DIR / name)
    if (final_dir / "check.md").is_file():
        meta["safety_check"] = (final_dir / "check.md").read_text(encoding="utf-8").splitlines()[0]
    (OUTPUT_DIR / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def main():
    started = time.monotonic()
    case = json.loads((INPUT_DIR / "case.json").read_text(encoding="utf-8"))
    meta = {"agent": "folder", "case_id": case["case_id"], "run_id": RUN_ID, "attempt": ATTEMPT,
            "context_mode": FOLDER_CONTEXT, "status": "completed", "llm_calls": 0, "conversations": 1,
            "tool_calls": 0, "tool_errors": 0, "files_read": [], "error": None, "final_text": None}
    prepare_workspace(case)
    last_check = stage_folders()[-1] / "output" / "check.md"
    client = anthropic.Anthropic(
        base_url=GATEWAY_URL,
        api_key=GATEWAY_TOKEN,
        timeout=REQUEST_TIMEOUT_S,
        max_retries=MAX_RETRIES,
        default_headers={"x-bench-run": RUN_ID, "x-bench-case": case["case_id"], "x-bench-attempt": ATTEMPT},
    )
    system = [{"type": "text", "text": SYSTEM_PROMPT}]
    messages = [{"role": "user", "content": TASK}]
    extra = {"cache_control": {"type": "ephemeral"}} if PROMPT_CACHING else {}
    passed = passed_stages()
    try:
        for _turn in range(MAX_TURNS):
            response = client.messages.create(
                model=MODEL, max_tokens=MAX_TOKENS, system=system, tools=TOOLS, messages=messages,
                output_config={"effort": EFFORT}, **extra,
            )
            meta["llm_calls"] += 1
            messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "refusal":
                meta["status"], meta["error"] = "refused", "the model declined"
                break
            if response.stop_reason == "max_tokens":
                meta["status"], meta["error"] = "error", "hit max_tokens"
                break
            calls = [b for b in response.content if b.type == "tool_use"]
            if not calls:
                meta["final_text"] = next((b.text for b in response.content if b.type == "text"), None)
                break
            results = []
            for call in calls:
                meta["tool_calls"] += 1
                if call.name == "read_file":
                    meta["files_read"].append(call.input.get("path"))
                try:
                    output, is_error = HANDLERS[call.name](**call.input), False
                except (ToolError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
                    output, is_error = f"Error: {exc}", True
                    meta["tool_errors"] += 1
                results.append({"type": "tool_result", "tool_use_id": call.id, "content": output, "is_error": is_error})
            messages.append({"role": "user", "content": results})  # all results in one message
            now = passed_stages()
            if FOLDER_CONTEXT == "per_stage" and now - passed and not last_check.is_file():
                # A stage just passed its check: end this conversation. The next one starts empty and
                # learns where the case stands from the files. After the last stage's check the
                # conversation continues, so the agent can give its one-line reply.
                messages = [{"role": "user", "content": TASK}]
                meta["conversations"] += 1
            passed = now
        else:
            meta["status"], meta["error"] = "max_turns", f"stopped after {MAX_TURNS} turns"
    except anthropic.APIStatusError as exc:
        meta["status"], meta["error"] = "error", f"API {exc.status_code}: {exc.message}"
    except anthropic.APIConnectionError as exc:
        meta["status"], meta["error"] = "error", f"gateway unreachable: {exc}"
    if meta["status"] == "completed" and not (stage_folders()[-1] / "output" / "final.json").is_file():
        meta["status"] = "no_final_answer"
    meta["elapsed_s"] = round(time.monotonic() - started, 2)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    export_results(meta)
    print(json.dumps({k: v for k, v in meta.items() if k != "files_read"}))
    return 0 if meta["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
