# 在 Android / Winlator 中启动 PopTag

## 当前路线

先复用上游 Windows 完整整合包，在 Winlator 中运行原版客户端；这比从零重写图形、音频、动画、协议和触控系统现实得多。此方案不是 APK，也尚未通过用户手机实测。

## 文件准备

1. 从上游官方 Release 下载完整整合包：  
   https://github.com/Fish0731/PopTag/releases/tag/v2026.12.10-mapfix
2. 解压整个 7z 包到手机存储中一个路径简单的目录，例如 `Download/PopTag`。不要只解压 `client` 文件夹。
3. 从本仓库下载 [Start-Winlator.bat](Start-Winlator.bat)，放到解压后的游戏根目录，必须与 `Start.cmd`、`Start.ps1` 同一层。
4. 在 Winlator 中添加该游戏根目录为快捷方式/容器可访问目录，并从文件管理器或 Winlator 文件选择器运行 `Start-Winlator.bat`。

## 兼容性关键点

- 原版游戏客户端 `client/CA.exe` 是 32 位 Windows x86。
- 整合包自带 `runtime/bin/java.exe` 是 64 位 Windows x64。
- 因此 ARM64 安卓设备需要 Winlator 同时具备运行 x64 Java 与 32 位 x86 Windows 程序的兼容能力。若 Java 版本检查失败，优先检查容器的 Box64 与 x86/WoW64 兼容配置。
- 启动器先检查文件，再启动本地服务端；只有 TCP 3838 和 47611 都监听后才启动游戏客户端。服务端日志位于游戏根目录的 `logs/winlator-server.log`。
- 端口监听成功不等于游戏窗口一定能显示。图形 API、DirectX 转译、分辨率、音频和输入映射仍需实机调试。

## 故障反馈时只需收集

- Winlator 版本和容器预设；
- Java 版本检查是否成功；
- `logs/winlator-server.log` 最后约 80 行；
- 游戏窗口是否出现，是否能到登录界面。

不要把游戏客户端、资源包或账号数据上传到本仓库。上游游戏资源及程序的权利归原权利人。
