# agent-said-at

> "What time did you say?"

Per-message timestamps for **Claude Code** and **Codex CLI** — small shell hooks, display-only, no services, nothing phoned home. All stamps use the local date and time in `YYYY-MM-DD HH:MM:SS` format.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%C2%B7%20Linux%20%C2%B7%20Windows(beta)-lightgrey.svg" alt="Platform">
</p>

<p>English · <a href="README.ko.md">한국어</a></p>

---

## What you get

**Claude Code** — your prompt's send time appears right below what you typed, and every assistant message starts with an inline stamp, including each separate block within a single turn:

```
❯ ship it
  UserPromptSubmit says: 2026-11-26 19:36:29
[2026-11-26 19:36:32] Here's the plan: ...
[2026-11-26 19:37:10] Done — tests pass.
```

- Assistant stamps are display-only, via the `MessageDisplay` hook: the transcript and the model's context keep the original text.
- Headless runs are exempt: under `claude -p` and the Agent SDK the "display" *is* stdout, so stamping there would corrupt the caller's data. The hook detects that (`CLAUDE_CODE_ENTRYPOINT=sdk-*`) and stays out of the way — piped output is byte-for-byte what Claude wrote, in both `--output-format text` and `.result` of `--output-format json`.
- `UserPromptSubmit says: ` is Claude Code's own label for hook messages — hardcoded in its renderer and not overridable from a hook, so the stamp itself stays bare (no icon, no arrow) to keep that line short.
- The send time also goes to the model as context (`Message sent at 2026-11-26 19:36:29 KST`), so asking *"what time did I send that?"* just works.
- A session-start check warns once if `jq` is missing; otherwise it stays silent.

**Codex CLI** — Codex has no display-rewrite hook, so stamps attach as system messages below the conversation flow instead of inline:

```
↑ 2026-11-26 19:49:46   ← when you sent your prompt
✓ 2026-11-26 19:52:03   ← when the turn finished
```

- `UserPromptSubmit` shows the send time. Unlike Claude Code, Codex also renders a hook's model-facing context on screen, so handing it the time there would print the same stamp twice — the Codex side stays display-only.
- `Stop` shows when the turn completed.

## Install

The intended way: **hand the address to the agent itself** and let it do the work.

### Claude Code

Paste into a Claude Code session:

```
Install the agent-said-at plugin from https://github.com/hierrr/agent-said-at
```

Claude runs the plugin commands for you. To do it by hand instead:

```
/plugin marketplace add hierrr/agent-said-at
/plugin install agent-said-at@agent-said-at
```

Start a new session (or `/clear`) — stamps appear from the next assistant message.

### Codex

Paste into a Codex session:

```
Install the agent-said-at plugin from https://github.com/hierrr/agent-said-at
```

To do it by hand instead:

```sh
codex plugin marketplace add hierrr/agent-said-at
codex plugin add agent-said-at@agent-said-at
```

Start a new conversation, open `/hooks`, and trust the two plugin-bundled hooks. No files are copied into `~/.codex/hooks/`.

## Update

After a new version is published to GitHub, update each machine that uses the plugin. Updating a development checkout alone does not update the installed plugin cache. You do not need to uninstall first.

**Claude Code** — run in your shell:

```sh
claude plugin marketplace update agent-said-at
claude plugin update agent-said-at@agent-said-at
```

In each open session, run `/reload-plugins` to apply the update without losing the conversation. If your version does not support it, restart and use `claude --resume` to select the existing conversation.

**Codex** — refresh the marketplace, then restart Codex so it loads the updated plugin:

```sh
codex plugin marketplace upgrade agent-said-at
```

Let running work finish before restarting. Use `codex resume` in the CLI, or reopen the existing conversation after restarting the desktop app, to continue your work.

If Codex asks you to review the hooks again, trust them in `/hooks`. See the [Claude Code update guide](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated) and [Codex marketplace guide](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli).

## Requirements

- **Claude Code display hook:** `jq` — preinstalled on macOS 15+; elsewhere `sudo apt-get install jq` (Linux) or `winget install jqlang.jq` (Windows). If it's missing, agent-said-at tells you once at session start and otherwise stays off without breaking anything.
- **Codex hooks:** plain POSIX `sh` — no dependencies.

## Windows (beta)

All hooks here are Bourne-shell scripts. On native Windows, Claude Code runs command hooks through PowerShell unless Git Bash is installed; with Git Bash present this should work, but it is untested. Treat native Windows as beta — WSL is the supported path.

## Uninstall

- **Claude Code:** `/plugin uninstall agent-said-at@agent-said-at`
- **Codex:** `codex plugin remove agent-said-at@agent-said-at`

## License

[MIT](LICENSE)
