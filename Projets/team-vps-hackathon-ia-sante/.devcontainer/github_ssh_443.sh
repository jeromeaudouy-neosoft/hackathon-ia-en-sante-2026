#!/usr/bin/env bash
# Route git's SSH traffic for github.com through ssh.github.com:443.
# From this devcontainer, connections to github.com:22 start fine and then stall
# right after key exchange (agent or not), while port 443 answers at once. Each
# stalled request also holds PyCharm's forwarded SSH agent, so the agent looks
# broken too. Remotes stay git@github.com:...; only the transport changes.
# ~/.ssh is not on a volume, so this runs on every container start; it does
# nothing when the config and host keys are already in place.
set -euo pipefail

ssh_dir="$HOME/.ssh"
config="$ssh_dir/config"
known_hosts="$ssh_dir/known_hosts"
marker="# managed by .devcontainer/github_ssh_443.sh"

mkdir -p "$ssh_dir"
chmod 700 "$ssh_dir"

if ! grep -qxF "$marker" "$config" 2>/dev/null; then
    {
        echo "$marker"
        echo "Host github.com"
        echo "    HostName ssh.github.com"
        echo "    Port 443"
        echo "    User git"
        echo
        [ -f "$config" ] && cat "$config"
    } > "$config.tmp"
    mv "$config.tmp" "$config"
    chmod 600 "$config"
fi

# Pin the host keys GitHub publishes (fetched over verified HTTPS) rather than
# trusting whatever answers on first connect.
if ! ssh-keygen -F '[ssh.github.com]:443' -f "$known_hosts" > /dev/null 2>&1; then
    keys="$(curl -fsS --max-time 15 https://api.github.com/meta \
        | python3 -I -c 'import json, sys; print("\n".join(json.load(sys.stdin)["ssh_keys"]))')"
    printf '%s\n' "$keys" | sed 's/^/[ssh.github.com]:443 /' >> "$known_hosts"
    chmod 644 "$known_hosts"
fi
