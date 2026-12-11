# Android 迁移状态

## 已确认的事实

- 上游仓库为 `Fish0731/PopTag`。
- 当前上游提供的是 Windows 原生客户端（CA.exe、DLL、资源）以及 Kotlin/Netty 服务端。
- 上游没有可直接编译的 Android 客户端源码，也没有可以直接发布成 APK 的 Gradle Android 工程。
- 因此不能把 Windows 客户端简单改名、套 WebView 或仅编译服务端就称为 Android 移植完成。

## 当前云端工作

工作流 `.github/workflows/cloud-build.yml` 在 GitHub Actions 的 Linux 云端构建上游服务端，并生成 `PopTag-Server-Linux.zip` 构建产物。该产物用于后续云端部署/联机验证，不是 Android 客户端。

## Winlator 试运行入口

已添加一个实验性启动脚本：[Start-Winlator.bat](Start-Winlator.bat)。它绕过原版 `Start.cmd` 调用的 PowerShell，直接用整合包自带的 `runtime/bin/java.exe` 启动本地服务端，等待 15 秒后再启动 `client/CA.exe`。

使用时把这个 BAT 文件下载后，放到原版整合包根目录（与 `Start.cmd` 同一层），再在 Winlator 中运行它。不要把它放进 `client` 子目录。此脚本尚未在真实安卓手机上验证；它只是绕过 PowerShell 启动链的测试方案，并不能保证 Winlator 的 x86/x64 兼容层一定能运行游戏。

原版启动脚本依赖 `powershell.exe`，其 `Start.ps1` 还调用 `Get-CimInstance` 和 `Get-NetTCPConnection` 检查进程与端口。这些 Windows 管理接口在 Wine/Winlator 环境中可能不可用，是启动无反应的一个具体排查方向。客户端 `CA.exe` 已确认是 32 位 Intel x86 Windows GUI 程序。

## 安卓可玩化的技术路线

1. 先通过云端构建验证上游服务端源码和依赖。
2. 评估 Windows 客户端在 Android 兼容层（例如 Winlator）中的运行情况；这一步需要真实安卓设备验证，云端 Linux CI 不能代替。
3. 如果原生客户端无法稳定运行，再评估移植客户端协议、资源加载、渲染、输入和音频到 Android 原生工程。这是实质性客户端开发，不是简单打包。
4. 最终验收必须在安卓设备上完成登录、大厅、建房和实际对局。

## 限制

- GitHub Actions runner 是临时构建环境，不是 24 小时在线游戏服务器。
- 不能在没有云服务器或持续运行主机的情况下承诺公网联机服务。
- 不将上游受版权保护的游戏二进制或资源重新打包公开分发。
