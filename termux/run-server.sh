#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

SRC_DIR="${POPTAG_SRC_DIR:-$HOME/PopTag-src}"
SERVER_DIR="$SRC_DIR/server"
LOG_DIR="$SRC_DIR/logs"
PID_FILE="$LOG_DIR/termux-server.pid"
OUT_LOG="$LOG_DIR/termux-server.log"
ERR_LOG="$LOG_DIR/termux-server.err"
JAVA_OPTS="${JAVA_OPTS:--Xms96m -Xmx512m -Dfile.encoding=UTF-8}"

die() { echo "[错误] $*" >&2; exit 1; }
need_build() {
  [ -d "$SERVER_DIR/target/classes" ] || die "尚未构建。先运行：bash termux/build-server.sh"
  [ -d "$SERVER_DIR/target/lib" ] || die "运行依赖目录不存在。先运行：bash termux/build-server.sh"
  command -v java >/dev/null 2>&1 || die "未找到 Java，请先安装 openjdk-21。"
}
mkdir -p "$LOG_DIR" "$SERVER_DIR/data/local-accounts"

is_running() {
  [ -f "$PID_FILE" ] || return 1
  local p
  p="$(cat "$PID_FILE" 2>/dev/null || true)"
  [ -n "$p" ] && kill -0 "$p" 2>/dev/null || return 1
  return 0
}
start_server() {
  need_build
  if is_running; then
    echo "[提示] 服务端已运行，PID $(cat "$PID_FILE")"
    return
  fi
  rm -f "$PID_FILE"
  echo "[启动] 正在启动 PopTag 服务端..."
  if command -v termux-wake-lock >/dev/null 2>&1; then termux-wake-lock || true; fi
  (
    cd "$SERVER_DIR"
    nohup java $JAVA_OPTS -cp "target/classes:target/lib/*" bnbemu.MainKt >>"$OUT_LOG" 2>>"$ERR_LOG" </dev/null &
    echo $! > "$PID_FILE"
  )
  local pid
  pid="$(cat "$PID_FILE")"
  sleep 3
  if ! kill -0 "$pid" 2>/dev/null; then
    rm -f "$PID_FILE"
    echo "[失败] 服务端进程退出，最近日志：" >&2
    tail -n 60 "$ERR_LOG" "$OUT_LOG" 2>/dev/null || true
    exit 1
  fi
  echo "[已启动] PID $pid"
  echo "日志：$OUT_LOG"
  echo "错误日志：$ERR_LOG"
  status_server
}
stop_server() {
  if ! is_running; then
    rm -f "$PID_FILE"
    echo "[提示] 服务端当前未运行"
    return
  fi
  local pid
  pid="$(cat "$PID_FILE")"
  kill "$pid" 2>/dev/null || true
  for ((i=0; i<20; i++)); do
    if ! kill -0 "$pid" 2>/dev/null; then
      rm -f "$PID_FILE"
      if command -v termux-wake-unlock >/dev/null 2>&1; then termux-wake-unlock || true; fi
      echo "[已停止]"
      return
    fi
    sleep 0.25
  done
  kill -9 "$pid" 2>/dev/null || true
  rm -f "$PID_FILE"
  if command -v termux-wake-unlock >/dev/null 2>&1; then termux-wake-unlock || true; fi
  echo "[已强制停止]"
}
status_server() {
  if is_running; then
    echo "运行状态：运行中（PID $(cat "$PID_FILE")）"
  else
    echo "运行状态：未运行"
  fi
  if command -v ss >/dev/null 2>&1; then
    echo "--- 当前相关监听端口 ---"
    ss -lntup 2>/dev/null | grep -E ':(3838|3839|4848|4849|47611|415[1-9]|4160)([[:space:]]|$)' || true
  fi
}
show_logs() {
  touch "$OUT_LOG" "$ERR_LOG"
  tail -n 100 -f "$OUT_LOG" "$ERR_LOG"
}
case "${1:-status}" in
  start) start_server ;;
  stop) stop_server ;;
  restart) stop_server; start_server ;;
  status) status_server ;;
  logs) show_logs ;;
  *)
    echo "用法：bash termux/run-server.sh {start|stop|restart|status|logs}"
    exit 2
    ;;
esac
