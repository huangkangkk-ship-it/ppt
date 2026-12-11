# Android 迁移状态

## 已确认的事实

- 上游仓库为 `Fish0731/PopTag`。
- 当前上游提供的是 Windows 原生客户端（CA.exe、DLL、资源）以及 Kotlin/Netty 服务端。
- 上游没有可直接编译的 Android 客户端源码，也没有可以直接发布成 APK 的 Gradle Android 工程。
- 因此不能把 Windows 客户端简单改名、套 WebView 或仅编译服务端就称为 Android 移植完成。

## 当前云端工作

工作流 `.github/workflows/cloud-build.yml` 在 GitHub Actions 的 Linux 云端构建上游服务端，并生成 `PopTag-Server-Linux.zip` 构建产物。该产物用于后续云端部署/联机验证，不是 Android 客户端。

## 安卓可玩化的技术路线

1. 先通过云端构建验证上游服务端源码和依赖。
2. 评估 Windows 客户端在 Android 兼容层（例如 Winlator）中的运行情况；这一步需要真实安卓设备验证，云端 Linux CI 不能代替。
3. 如果原生客户端无法稳定运行，再评估移植客户端协议、资源加载、渲染、输入和音频到 Android 原生工程。这是实质性客户端开发，不是简单打包。
4. 最终验收必须在安卓设备上完成登录、大厅、建房和实际对局。

## 限制

- GitHub Actions runner 是临时构建环境，不是 24 小时在线游戏服务器。
- 不能在没有云服务器或持续运行主机的情况下承诺公网联机服务。
- 不将上游受版权保护的游戏二进制或资源重新打包公开分发。
