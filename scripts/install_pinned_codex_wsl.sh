#!/usr/bin/env bash
# Install the approved x86-64 Linux Codex CLI without sudo or PATH changes.
set -euo pipefail
umask 077

[[ $(uname -sm) == "Linux x86_64" ]]
version=0.179.0
asset=codex-x86_64-unknown-linux-musl
digest=8b465d21c85547983e2b4c789f5c05075b746fcff7cd67455b65481c78c93e74
directory="$HOME/.local/opt/codex/$version"
scratch=$(mktemp -d)
trap 'rm -f -- "$scratch/$asset.tar.gz" "$scratch/$asset"; rmdir -- "$scratch"' EXIT

curl -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
  --output "$scratch/$asset.tar.gz" \
  "https://github.com/openai/codex/releases/download/rust-v$version/$asset.tar.gz"
printf '%s  %s\n' "$digest" "$scratch/$asset.tar.gz" | sha256sum --check --status
tar -xzf "$scratch/$asset.tar.gz" -C "$scratch" -- "$asset"
mkdir -p -- "$directory"
if [[ -e "$directory/codex" ]]; then
  cmp -- "$scratch/$asset" "$directory/codex"
else
  install -m 0755 -- "$scratch/$asset" "$directory/codex"
fi
printf 'Installed verified Codex %s at %s\n' "$version" "$directory/codex"
