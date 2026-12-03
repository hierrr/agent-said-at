#!/usr/bin/env python3
"""Local timestamps for Antigravity CLI's interactive status line.

Hooks only save timing metadata and return {}. No text is injected into the
conversation or model context. Headless and unknown launch modes do nothing.
"""
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

EVENTS = ("PreInvocation", "PostInvocation")
TAIL_BYTES = 8 * 1024 * 1024


def interactive_cli(parent=None, table=None):
    """Accept a known interactive agy ancestor; fail closed on ps failures."""
    if table is None:
        try:
            done = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True,
                                  text=True, timeout=0.5, check=False)
            if done.returncode:
                return False
            table = {}
            for line in done.stdout.splitlines():
                fields = line.strip().split(None, 2)
                if len(fields) == 3:
                    table[int(fields[0])] = (int(fields[1]), fields[2])
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
    pid = os.getppid() if parent is None else parent
    for _ in range(20):
        ppid, command = table.get(pid, (0, ""))
        try:
            argv = shlex.split(command)
        except ValueError:
            return False
        if argv and Path(argv[0]).name in ("agy", "agy.exe"):
            flags = argv[1:]
            if flags and flags[0] == "acp":
                return False
            if any(a in ("-p", "--print", "--prompt") or
                   a.startswith(("-p=", "--print=", "--prompt=", "--input-format=")) for a in flags):
                return False
            if "--input-format" in flags:
                return False
            return True
        if ppid <= 1:
            break
        pid = ppid
    return False


def latest_messages(path):
    """Only metadata is retained. Partial/unknown rows are ignored safely.

    Looking at the tail keeps a long conversation from slowing every model
    invocation. An unrecognizable or unusually large record means no stamp.
    """
    latest = {}
    with Path(path).open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        stream.seek(max(0, stream.tell() - TAIL_BYTES))
        for line in stream:
            try:
                row = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            if not isinstance(row, dict):
                continue
            kind = row.get("type")
            if kind == "USER_INPUT" and row.get("source") == "USER_EXPLICIT":
                target = "prompt"
            elif kind == "PLANNER_RESPONSE" and row.get("status") == "DONE":
                target = "response"
            else:
                continue
            step = row.get("step_index")
            when = row.get("created_at")
            if isinstance(step, bool) or not isinstance(step, int) or not isinstance(when, str):
                continue
            try:
                timestamp = datetime.fromisoformat(when.replace("Z", "+00:00"))
            except ValueError:
                continue
            if timestamp.tzinfo is None:
                continue
            latest[target] = {"marker": [step, when], "stamp": timestamp.astimezone().strftime("%Y-%m-%d %H:%M:%S"),
                              "has_text": isinstance(row.get("content"), str) and bool(row["content"].strip())}
    return latest


def state_directory():
    root = os.environ.get("XDG_STATE_HOME")
    return (Path(root) if root and Path(root).is_absolute() else Path.home() / ".local/state") / "agent-said-at/antigravity"


@contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def save_state(path, value):
    fd, temporary = tempfile.mkstemp(prefix=".timestamp-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, separators=(",", ":"))
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def session_path(sid, state_dir=None):
    directory = Path(state_dir) if state_dir is not None else state_directory()
    return directory / (hashlib.sha256(sid.encode()).hexdigest() + ".json")


def hook(event, payload, *, state_dir=None, interactive=None):
    if event not in EVENTS or not isinstance(payload, dict):
        return {}
    if not (interactive_cli() if interactive is None else interactive):
        return {}
    sid, transcript = payload.get("conversationId"), payload.get("transcriptPath")
    if not isinstance(sid, str) or not sid or not isinstance(transcript, str) or not transcript:
        return {}
    root_sid = payload.get("rootConversationId")
    if root_sid and root_sid != sid:
        return {}  # Subagents must not repeat the person's send-time marker.
    state_path = session_path(sid, state_dir)
    try:
        with locked(state_path):
            try:
                state = json.loads(state_path.read_text())
                if not isinstance(state, dict):
                    state = {}
            except (OSError, ValueError):
                state = {}
            messages = latest_messages(transcript)
            kind = "prompt" if event == "PreInvocation" else "response"
            message = messages.get(kind)
            if not message or (kind == "response" and not message["has_text"]):
                return {}
            if kind == "response":
                prompt_marker = (messages.get("prompt") or {}).get("marker") or state.get("prompt")
                if not prompt_marker or message["marker"][0] <= prompt_marker[0]:
                    return {}
                initial_steps = payload.get("initialNumSteps")
                if (isinstance(initial_steps, int) and not isinstance(initial_steps, bool)
                        and message["marker"][0] < initial_steps):
                    return {}
            if state.get(kind) == message["marker"]:
                return {}
            state[kind] = message["marker"]
            # created_at is the prompt's send time, but for a planner response
            # it can precede generation. Stamp the visible response after this
            # invocation completes, matching the other integrations' behavior.
            state[kind + "_stamp"] = (message["stamp"] if kind == "prompt" else
                                      datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S"))
            if kind == "prompt":
                state["response_stamp"] = ""
            save_state(state_path, state)
    except (OSError, ValueError, TypeError):
        pass
    return {}


def statusline(payload, *, state_dir=None, interactive=None):
    """Read only this conversation's stamps; never infer a completion time."""
    if not isinstance(payload, dict) or not (interactive_cli() if interactive is None else interactive):
        return ""
    sid = payload.get("conversation_id") or payload.get("session_id")
    if not isinstance(sid, str) or not sid:
        return ""
    try:
        state = json.loads(session_path(sid, state_dir).read_text())
        if not isinstance(state, dict):
            return ""
        stamps = []
        for kind in ("prompt", "response"):
            stamp = state.get(kind + "_stamp", "")
            if not stamp:
                stamps.append("—")
            else:
                # Validate persisted display data before writing to a terminal.
                datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
                stamps.append(stamp)
        return "↑ " + stamps[0] + " · ✓ " + stamps[1]
    except (OSError, ValueError, TypeError):
        return ""


def main():
    event = sys.argv[1] if len(sys.argv) == 2 else ""
    try:
        payload = json.load(sys.stdin)
        result = statusline(payload) if event == "statusline" else hook(event, payload)
    except Exception:
        result = "" if event == "statusline" else {}
    if event == "statusline":
        if result:
            print(result)
    else:
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
