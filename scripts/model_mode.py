"""Edit only project-native Codex model defaults. Never dispatch or restart a task."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import tomllib

PROJECT = Path(__file__).resolve().parents[1] / ".codex"
MODES = {
    "astra": ("gpt-6.3-astra", "high"),
    "sol": ("gpt-6.2-sol", "high"),
    "luna": ("gpt-6-luna", "medium"),
}
AUXILIARY = {"research", "viral_research", "mechanical_research", "asset", "default_subagent"}


def target(mode, role):
    if mode == "mixed":
        mode = "luna" if role in AUXILIARY else "astra"
    return MODES[mode]


def current(thread=None):
    """Use only this thread's last turn context. Do not infer the model from a TOML."""
    tid = thread or os.environ.get("CODEX_THREAD_ID", "")
    if not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", tid):
        return None
    sessions = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    found = None
    try:
        for path in sessions.glob(f"*/*/*/*-{tid}.jsonl"):
            with path.open("rb") as stream:
                # A turn can contain large media. Skip all unrelated chunks before decoding.
                for line in stream:
                    if b'"turn_context"' not in line[:110]:
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if event.get("type") == "turn_context":
                        data = event["payload"]
                        found = data.get("model"), data.get("effort")
    except OSError:
        return None
    return found


def replace_fields(text, fields):
    for key, value in fields.items():
        text, count = re.subn(rf'^({key}\s*=\s*)"[^"]*"', rf'\g<1>"{value}"', text, flags=re.M)
        if count != 1:
            raise ValueError(f"Expected one existing native setting for {key}")
    tomllib.loads(text)
    return text


def apply(mode=None, role=None, *, root=PROJECT, dry=False):
    paths = {"producer": root / "config.toml", **{
        f.stem: f for f in sorted((root / "agents").glob("*.toml"))
    }}
    if role is not None and role not in paths:
        raise ValueError("Unknown role. Choose " + ", ".join(paths))
    settings, edits = {}, {}
    for name, path in paths.items():
        before = after = path.read_text()
        if mode and role in (None, name):
            model, effort = target(mode, name)
            fields = dict(model=model, model_reasoning_effort=effort)
            if name == "producer" and not role:
                default, default_effort = target(mode, "default_subagent")
                fields.update(default_subagent_model=default,
                              default_subagent_reasoning_effort=default_effort)
            after = replace_fields(before, fields)
        config = tomllib.loads(after)
        settings[name] = config["model"], config["model_reasoning_effort"]
        if name == "producer":
            agents = config["agents"]
            settings["default_subagent"] = agents["default_subagent_model"], agents["default_subagent_reasoning_effort"]
        if before != after:
            edits[path] = before, after
    if not dry:
        for path, (before, after) in edits.items():
            if path.read_text() != before:
                raise ValueError(f"{path} changed during selection")
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(after.encode())
            staged = Path(tmp.name)
            staged.chmod(path.stat().st_mode & 0o777)
            staged.replace(path)
    return settings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", type=str.lower, choices=[*MODES, "mixed"])
    parser.add_argument("--role", help="Only update that named specialist or producer")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--thread", help="Read actual native model and effort for an assigned thread ID")
    parser.add_argument("--expect", type=str.lower, choices=[*MODES, "mixed"],
                        help="Verify this thread, independently of project defaults")
    args = parser.parse_args()
    configured = apply(args.mode, args.role, dry=args.dry_run)
    actual = current(args.thread)
    expected = target(args.expect, args.role or "producer") if args.expect else configured[args.role or "producer"]
    status = "UNKNOWN" if not actual else ("MATCH" if actual == expected else "DIFFERENT")
    print(json.dumps({"proposed" if args.dry_run else "configured": configured,
                      "last_turn": actual, "expected": expected, "verification": status}, ensure_ascii=False))
    if args.expect and status != "MATCH":
        raise SystemExit(1)
