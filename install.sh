#!/usr/bin/env bash
# Installs and starts the job bot. Safe to run again: it never deletes data.
set -euo pipefail
cd "$(dirname "$0")"

fail() { echo "ERROR: $*" >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "run this without sudo."
command -v docker >/dev/null || fail "Docker is missing. Install it from https://docs.docker.com/engine/install/ and try again."
docker compose version >/dev/null 2>&1 || fail "the Docker Compose plugin is missing."
docker info >/dev/null 2>&1 || fail "cannot talk to Docker. Is it running, and does your user have access?"

if [ ! -d profile ]; then
  cp -r profile.example profile
  chmod 600 profile/contact.json
  echo "Created profile/ with a fictional candidate."
  echo "Replace the contents of its three files with your own facts, then run ./install.sh again."
  exit 0
fi
if cmp -s profile/profile.md profile.example/profile.md; then
  echo "WARNING: profile/profile.md is still the fictional example."
fi

mkdir -p hermes-data data/cvs
chmod 700 hermes-data
printf 'HERMES_UID=%s\nHERMES_GID=%s\nTZ=%s\n' "$(id -u)" "$(id -g)" "${TZ:-$(cat /etc/timezone 2>/dev/null || echo UTC)}" > .env
[ -f hermes-data/config.yaml ] || cp config.initial.yaml hermes-data/config.yaml

if ! grep -qs '^DISCORD_BOT_TOKEN=' hermes-data/.env; then
  echo "Discord details (see README.md, step 1)."
  read -rsp "Bot token (hidden): " token; echo
  read -rp "Your user ID: " user
  read -rp "Job channel ID: " channel
  [ -n "$token" ] || fail "the token is missing."
  [[ "$user" =~ ^[0-9]{15,20}$ && "$channel" =~ ^[0-9]{15,20}$ ]] || fail "IDs are numbers with 15 to 20 digits."
  touch hermes-data/.env; chmod 600 hermes-data/.env
  cat >> hermes-data/.env <<EOF
DISCORD_BOT_TOKEN=$token
DISCORD_ALLOWED_USERS=$user
DISCORD_FREE_RESPONSE_CHANNELS=$channel
DISCORD_AUTO_THREAD=true
DISCORD_FREE_RESPONSE_AUTO_THREAD=true
EOF
fi

echo "Downloading Hermes and adding LaTeX. The first time takes several minutes..."
docker compose build --pull

if [ ! -f hermes-data/.model-ok ]; then
  # A running bot and the model wizard would fight over the same data folder.
  docker compose down
  echo "Choose the AI provider and model."
  docker compose run --rm hermes model
  touch hermes-data/.model-ok
fi

docker compose up -d --force-recreate
echo
echo "Done. Paste a job link in your Discord channel."
echo "Logs: docker compose logs -f     Stop: docker compose down"
