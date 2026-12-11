#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

REPO_URL="https://github.com/Fish0731/PopTag.git"
SRC_DIR="${HOME}/PopTag-src"

echo "== PopTag Android/Termux 服务端构建验证 =="
pkg update -y
pkg install -y git openjdk-17 maven

if [ -d "$SRC_DIR/.git" ]; then
  git -C "$SRC_DIR" pull --ff-only
else
  git clone "$REPO_URL" "$SRC_DIR"
fi

cd "$SRC_DIR/server"
echo "Java:"
java -version
echo "Maven:"
mvn -version

echo "开始编译 Kotlin 服务端（暂不运行）..."
mvn -DskipTests compile

echo
echo "编译完成。注意：这只验证服务端，不是 Android 游戏客户端，也不是 APK。"
echo "下一步需要在手机上运行服务端并检查 TCP/UDP 端口。"
