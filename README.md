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
