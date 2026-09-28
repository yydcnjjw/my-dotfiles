# Dotfiles

My dotfiles managed by [chezmoi](https://www.chezmoi.io/).

## Managed Files

- **Git**: `.gitconfig`
- **Tmux**: `.tmux.conf`
- **Zsh**: `.zshenv`, `.zshrc`

## Quick Start

1. Install `chezmoi`.
2. Initialize and apply:

```bash
chezmoi init --apply <your-github-username>
```

## Usage

Edit a file:

```bash
chezmoi edit ~/.zshrc
```

Apply changes:

```bash
chezmoi apply
```

## Global DNS with systemd-resolved

On systemd 261 or newer, this repo can opt a host into a shared DNS path for
the host and all Docker containers. The feature is disabled by default. Enable
it in the host's chezmoi data and keep the machine-specific address out of the
repository:

```toml
[data]
configure_systemd_resolved = true
systemd_resolved_yydcnjjw_ipv4 = "<private IPv4 address>"
```

When enabled, `chezmoi apply`:

- configures NetworkManager to use `systemd-resolved` and points
  `/etc/resolv.conf` at its local stub;
- publishes `yydcnjjw.com` through a native
  `/etc/systemd/resolve/static.d/*.rr` A record;
- keeps host-only `/etc/hosts` entries local by checking NSS `files` before
  resolved and setting `ReadEtcHosts=no`;
- makes Docker use the resolved listener on the detected default bridge
  gateway while preserving all unrelated `daemon.json` keys;
- disables LLMNR, mDNS, and public fallback resolvers without changing the
  DNS servers supplied by NetworkManager; and
- backs up the pre-apply files, validates host and container resolution, and
  restores the previous configuration if validation fails.

The first apply requests sudo, hot-reloads NetworkManager's DNS configuration,
and restarts systemd-resolved and Docker. Running containers are briefly
interrupted. Existing containers with an automatic restart policy are checked
after Docker returns.

## Remote Notifications

This repo includes three notification helpers:

- `local-notify`: displays a notification on the current machine. On Linux desktops it runs `notify-send` with the active user session bus; on WSL2 it sends a Windows toast notification through PowerShell.
- `remote-notify`: connects over `SSH` and asks the destination machine to run `local-notify`.
- `agent-notify`: shared routing helper for non-interactive agent hooks. It sends through `remote-notify` when `REMOTE_NOTIFY_HOST` is set, otherwise it falls back to `local-notify`, then to stdout.

### Desktop Host Requirements

The destination desktop machine needs `local-notify` installed from this repo.

Linux desktop targets also need:

- `notify-send`
- an active user session with the usual user bus at `/run/user/<uid>/bus`

WSL2 targets need a usable Windows PowerShell path. BurntToast is optional; without it, `local-notify` falls back to Windows Forms.

`local-notify` only exports `XDG_RUNTIME_DIR` and `DBUS_SESSION_BUS_ADDRESS` for the local user session before running `notify-send`. It does not expose the full session bus directly over the network.

### Remote Setup

On the sending machine, install `remote-notify` from this repo and point `REMOTE_NOTIFY_HOST` at the desktop machine that should display notifications. On that desktop target, install `local-notify` from this repo:

```bash
export REMOTE_NOTIFY_HOST="your-desktop"
```

Authentication and transport are handled by `SSH`, so your remote environment must already be able to connect to that host.

### Send A Notification

Call `remote-notify` from the remote machine:

```bash
remote-notify "build finished" "all tasks passed"
```

You can also override the target host for one call:

```bash
remote-notify --host "your-desktop" "deploy complete"
```

### `notify-send` Compatibility Layer

`dot_zshrc.tmpl` defines a shell `notify-send` function when `remote-notify` is available.

- If `REMOTE_NOTIFY_HOST` is set, `notify-send ...` forwards to `remote-notify`.
- If `REMOTE_NOTIFY_HOST` is not set, it falls back to the original local `notify-send` binary.

This keeps normal local notifications working while letting the same `notify-send` command route through the remote wrapper when the environment variable is present.

Codex, Gemini, and OpenCode notification hooks call `agent-notify`, so their routing behavior stays centralized. This avoids relying on interactive shell functions in non-interactive hook processes.

For Codex, chezmoi manages only the top-level `notify` key in `~/.codex/config.toml` and preserves the rest of that file. Applying this repo registers `~/.local/bin/codex-notify` without taking ownership of Codex model, plugin, or UI settings.

Codex notifications carry filtered turn evidence — the complete last user message, final assistant message, and optional project directory name — over standard input. SSH command lines do not contain that content. Thread IDs, turn IDs, absolute paths, and earlier user messages are discarded before routing.

### Notification Log

Delivered notifications append one single-line record to `${XDG_CACHE_HOME:-~/.cache}/agent-notify/notifications.log`. Each line records the timestamp, selected route (`remote`, `local`, or `stdout`), app name, summary, and message. Codex records are written on the machine that displays the notification and also include whether AI generation succeeded or fell back; they contain the generated display content, not the original user message, complete assistant response, or spoken message. Log write failures are ignored so notifications still continue.

### Notification Voice

`local-notify` can play a short Japanese voice message on the machine that displays the notification, so `remote-notify` automatically plays audio on the destination desktop host. WSL2 keeps text-only Windows notifications.

Voice support uses `notify-voice`, an OpenAI-compatible HTTP API, and a local HTTP TTS service. OpenAI-compatible requests default to `http://localhost:7777/v1/chat/completions` with model `gpt-5.6-luna`. The TTS request defaults to `http://localhost:8000/tts` and sends `{"text": "...", "lang": "Japanese", "translate": false}`.

Codex uses `codex-notification-content` to make one AI request for a structured result containing the outcome state, Chinese display digest, required next action, and Japanese spoken message. The fixed title distinguishes `已完成`, `需要输入`, `未能完成`, and `结果待确认`, independently marking `需要操作` when necessary. The display notification is sent before `notify-voice --text` synthesizes the pre-generated Japanese message; TTS or playback failure never suppresses the display notification. Gemini and OpenCode retain the existing shared voice-polish flow.

Codex gives the model the complete filtered turn evidence without truncation and waits at most five seconds. Invalid JSON, invalid fields, API errors, oversized requests, and timeouts do not trigger a second AI call. They produce a `结果待确认` notification using the first non-empty line of the assistant response, capped at 120 characters, and the spoken fallback `Codexから結果が届いたわ。内容を確認して。`.

Useful environment variables:

- `NOTIFY_VOICE_ENABLED=0`: disable voice playback.
- `NOTIFY_VOICE_TIMEOUT=20`: maximum seconds `local-notify` waits for voice playback. Codex display notifications are already visible before this wait begins.
- `NOTIFY_VOICE_TTS_URL=http://localhost:8000/tts`: local TTS service URL.
- `NOTIFY_VOICE_OPENAI_BASE_URL=http://localhost:7777`: OpenAI-compatible API base URL.
- `NOTIFY_VOICE_OPENAI_MODEL=gpt-5.6-luna`: OpenAI-compatible model name.
- `NOTIFY_VOICE_OPENAI_TIMEOUT=5`: seconds to wait for the shared Gemini/OpenCode polish request before falling back. Codex content generation uses the fixed five-second limit described above.

Codex stores at most 50 validated structured results under `${XDG_CACHE_HOME:-~/.cache}/codex-notification/`, keyed by the complete turn evidence, model, API base URL, and prompt version `v2`. Failed or fallback generations are not cached. `notify-voice` retains its text-polish and generated WAV caches under `${XDG_CACHE_HOME:-~/.cache}/notify-voice/`; pre-generated Codex speech uses only the WAV layer.

For debugging, Codex content generation appends event names such as cache hits, API failures, and validation failures to `${XDG_CACHE_HOME:-~/.cache}/codex-notification/debug.log`; it never records turn evidence or generated speech. `notify-voice` separately logs TTS and playback events to `${XDG_CACHE_HOME:-~/.cache}/notify-voice/debug.log`. Logs are kept to roughly 1 MB, and log write failures do not block notifications.
