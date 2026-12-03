#!/usr/bin/env python3
"""Install/update Antigravity timestamp hooks and status line (macOS/Linux)."""
import argparse
import json
from pathlib import Path
import shlex
import sys
import tempfile
import os
import time

NAME = "agent-said-at"
FILES = ("plugin.json", "hooks.json", "scripts/timestamp.py")


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".agent-said-at-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def install(home, *, uninstall=False, source=None):
    home = Path(home).expanduser().resolve()
    source = Path(source) if source is not None else Path(__file__).resolve().parent
    runtime = home / ".local/share/agent-said-at/antigravity"
    hooks_path = (home / ".gemini/config/hooks.json").resolve()
    settings_path = (home / ".gemini/antigravity-cli/settings.json").resolve()
    original = hooks_path.read_bytes() if hooks_path.exists() else None
    doc = json.loads(original) if original is not None else {}
    if not isinstance(doc, dict):
        raise ValueError("Antigravity hooks.json must contain a JSON object")
    settings_original = settings_path.read_bytes() if settings_path.exists() else None
    settings = json.loads(settings_original) if settings_original is not None else {}
    if not isinstance(settings, dict):
        raise ValueError("Antigravity settings.json must contain a JSON object")
    status_command = "python3 " + shlex.quote(str(runtime / "scripts/timestamp.py")) + " statusline"
    status = settings.get("statusLine")
    owned_status = isinstance(status, dict) and status.get("command") == status_command
    if uninstall:
        doc.pop(NAME, None)
        if owned_status:
            settings.pop("statusLine")
    else:
        if "statusLine" in settings and not owned_status:
            raise ValueError("A custom statusLine already exists; nothing was changed. "
                             "Integrate the timestamp statusline command with your existing command manually.")
        # Validate every source before modifying a user's installation.
        contents = {name: (source / name).read_bytes() for name in FILES}
        wanted = json.loads(contents["hooks.json"])[NAME]
        if isinstance(doc.get(NAME), dict) and doc[NAME].get("enabled") is False:
            wanted["enabled"] = False
        for event in ("PreInvocation", "PostInvocation"):
            wanted[event][0]["command"] = "python3 " + shlex.quote(str(runtime / "scripts/timestamp.py")) + " " + event
        for name, content in contents.items():
            target = runtime / name
            if not target.is_file() or target.read_bytes() != content:
                write_atomic(target, content)
        doc[NAME] = wanted
        settings["statusLine"] = (status if owned_status else
                                  {"type": "command", "command": status_command, "stack_with_default": True})
    changed = False
    for path, updated, before in ((hooks_path, doc, original), (settings_path, settings, settings_original)):
        if updated == (json.loads(before) if before is not None else {}):
            continue
        if before is not None:
            backup = path.with_name(path.name + ".bak-agent-said-at-" + str(time.time_ns()))
            write_atomic(backup, before)
        write_atomic(path, (json.dumps(updated, indent=2, ensure_ascii=False) + "\n").encode())
        changed = True
    if uninstall:
        for name in FILES:
            (runtime / name).unlink(missing_ok=True)
        for path in (runtime / "scripts", runtime):
            try:
                path.rmdir()
            except OSError:
                pass
    return hooks_path, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home(), help="User home; also useful for an isolated installation test")
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    if os.name == "nt":
        parser.error("Use WSL: native Windows is not supported by this Antigravity integration")
    try:
        path, changed = install(args.home, uninstall=args.uninstall)
    except (OSError, ValueError, KeyError) as exc:
        print("agent-said-at: " + str(exc), file=sys.stderr)
        return 1
    print("agent-said-at: " + ("removed" if args.uninstall else "installed") + " (" + str(path) + ")")
    if changed and not args.uninstall:
        print("Start a new Antigravity CLI session to load the hooks and timestamp status line. Existing hooks were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
