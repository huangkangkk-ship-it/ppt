# PopTag Android 迁移工作区

本仓库用于推进 [Fish0731/PopTag](https://github.com/Fish0731/PopTag) 在 Android 手机上的运行适配。原仓库保持不变，迁移脚本、验证记录和 Android 侧代码只放在本仓库。

## 真实技术边界

原版游戏客户端是 Windows 原生程序（CA.exe、DLL 和资源），原仓库没有可直接编译的 Android 客户端源码。因此不能把 CA.exe 直接转换成 APK，也不能用 WebView 壳冒充移植完成。

原项目已有 Kotlin/Netty 独立服务端。当前路线是先让 Android/Termux 承载服务端，再验证 Winlator 中的 Windows 客户端能否连接本机服务端。客户端稳定运行后，才进入触控适配和 APK 启动器阶段。

## Android 当前操作入口

在 Termux 中先确认 GitHub CLI 已登录（你的仓库是私有仓库），再克隆迁移仓库：

```sh
pkg install -y gh git
gh auth status
gh repo clone huangkangkk-ship-it/ppt ~/ppt
cd ~/ppt
bash termux/build-server.sh
bash termux/run-server.sh start
bash termux/run-server.sh status
bash termux/run-server.sh logs
bash termux/run-server.sh stop
```

构建脚本会安装 Git、OpenJDK 21、Maven，获取原版服务端源码并编译 Kotlin 代码、下载运行依赖。服务端运行数据保存在 `~/PopTag-src/server/data/local-accounts`，日志在 `~/PopTag-src/logs`。

若手机内存较小，可在启动前设置较低堆内存，例如：

```sh
JAVA_OPTS="-Xms64m -Xmx384m" bash termux/run-server.sh start
```

## 迁移阶段

- [x] 确认原仓库结构、服务端入口与客户端限制
- [x] 建立独立迁移工作仓库
- [x] 编写 Termux 构建和后台启动/停止/日志脚本
- [ ] 在 Android ARM64 实机完成 Java/Maven 构建
- [ ] 实测 Netty TCP/UDP 监听与回环连接
- [ ] 验证 Winlator 中 CA.exe 的运行与本机服务端连接
- [ ] 设计触控映射、屏幕比例和声音适配
- [ ] 评估是否能封装成真正可用的 Android APK

## 验证原则

- GitHub Actions 的 Linux 构建通过不等于 Android ARM64 实机通过。
- 服务端启动不等于客户端可玩。
- 必须以手机实际登录、进入大厅、开房、进入对局为最终验收。
- 不提交原版客户端二进制、账号数据、密码或个人存档。
- 发布或分发游戏资源前核实原项目及第三方资源许可。
