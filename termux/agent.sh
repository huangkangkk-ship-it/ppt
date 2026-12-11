#!/data/data/com.termux/files/usr/bin/bash
# Restricted GitHub task bridge. Run from the cloned ppt repository root.
set -u

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR" || exit 1
BRANCH="main"
REQUEST="control/request.txt"
RESULT="control/result.txt"
STATE="$HOME/.ppt-agent-last-id"
POLL_SECONDS="${POLL_SECONDS:-20}"

mkdir -p control
git config user.name "Termux PPT Agent"
git config user.email "termux-agent@users.noreply.github.com"

echo "[agent] PPT Termux bridge started. Polling every ${POLL_SECONDS}s."
echo "[agent] Allowed actions: build, start, status, logs, stop"
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock

while true; do
  git pull --rebase origin "$BRANCH" >/dev/null 2>&1 || true

  if [ -f "$REQUEST" ]; then
    LINE="$(head -n 1 "$REQUEST" | tr -d '\r')"
    ID="${LINE%%|*}"
    ACTION="${LINE#*|}"
    LAST_ID="$(cat "$STATE" 2>/dev/null || true)"

    if [ -n "$ID" ] && [ "$ID" != "$LINE" ] && [ "$ACTION" != "none" ] && [ "$ID" != "$LAST_ID" ]; then
      echo "[agent] Received task $ID: $ACTION"
      OUT="$(mktemp)"
      RC=0
      case "$ACTION" in
        build)  bash termux/build-server.sh >"$OUT" 2>&1 || RC=$? ;;
        start)  bash termux/run-server.sh start >"$OUT" 2>&1 || RC=$? ;;
        status) bash termux/run-server.sh status >"$OUT" 2>&1 || RC=$? ;;
        logs)   bash termux/run-server.sh logs >"$OUT" 2>&1 || RC=$? ;;
        stop)   bash termux/run-server.sh stop >"$OUT" 2>&1 || RC=$? ;;
        *)      printf 'Rejected: unsupported action.\nAllowed: build, start, status, logs, stop\n' >"$OUT"; RC=64 ;;
      esac

      {
        printf 'task_id: %s\naction: %s\nexit_code: %s\n' "$ID" "$ACTION" "$RC"
        printf '%s\n' '--- output ---'
        cat "$OUT"
      } > "$RESULT"
      rm -f "$OUT"
      git add "$RESULT"
      git commit -m "Termux agent result $ID" >/dev/null 2>&1 || true
      git pull --rebase origin "$BRANCH" >/dev/null 2>&1 || true
      if git push origin "$BRANCH"; then
        printf '%s' "$ID" > "$STATE"
      else
        echo "[agent] Push failed; task will be retried after next poll."
      fi
    fi
  fi

  sleep "$POLL_SECONDS"
done
