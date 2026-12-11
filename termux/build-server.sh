#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

REPO_URL="https://github.com/Fish0731/PopTag.git"
SRC_DIR="${POPTAG_SRC_DIR:-$HOME/PopTag-src}"
SERVER_DIR="$SRC_DIR/server"

fail() { echo "[失败] $*" >&2; exit 1; }
command -v pkg >/dev/null 2>&1 || fail "请在 Termux 终端内运行此脚本。"

echo "=========================================="
echo " PopTag Android / Termux 服务端安装与构建"
echo "=========================================="
echo "[1/5] 更新 Termux 软件包..."
pkg update -y
echo "[2/5] 安装构建依赖（Java 21、Maven、Git）..."
pkg install -y git openjdk-21 maven iproute2

echo "[3/5] 获取原版服务端源码..."
if [ -d "$SRC_DIR/.git" ]; then
  git -C "$SRC_DIR" fetch --depth=1 origin main
  git -C "$SRC_DIR" reset --hard FETCH_HEAD
else
  git clone --depth=1 "$REPO_URL" "$SRC_DIR"
fi
[ -f "$SERVER_DIR/pom.xml" ] || fail "没有找到 server/pom.xml，源码目录不正确。"

echo "[4/5] 检查 Java 与 Maven..."
java -version
JAVA_MAJOR="$(java -version 2>&1 | head -n 1 | sed 's/.*version "\([0-9]*\).*/\1/')"
[ -n "$JAVA_MAJOR" ] && [ "$JAVA_MAJOR" -ge 21 ] || fail "需要 Java 21 或更高版本。"
mvn -version

echo "[5/5] 编译服务端并复制运行依赖..."
cd "$SERVER_DIR"
mvn -B -DskipTests clean compile dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib

mkdir -p "$SERVER_DIR/data/local-accounts" "$SRC_DIR/logs"
[ -f "$SERVER_DIR/Config.yaml" ] || fail "缺少 server/Config.yaml"

echo
echo "[成功] 服务端构建完成。"
echo "源码位置：$SRC_DIR"
echo "启动命令：bash $HOME/ppt/termux/run-server.sh start"
echo "如果本仓库不在 ~/ppt，请进入仓库目录后运行：bash termux/run-server.sh start"
echo "注意：此结果仅代表服务端构建成功，不代表 Windows 客户端已能在 Android 运行。"
