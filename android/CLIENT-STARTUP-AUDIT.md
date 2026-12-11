# 原版 Windows 客户端启动链检查

本报告来自 GitHub Actions 对上游 Release 包的只读检查。CI 下载并校验了整合包，但没有把原版游戏二进制或资源重新上传到本仓库。

## 已确认的包结构

- 根目录有 `Start.cmd`、`Start.ps1`、`Stop.cmd`、`Stop.ps1`。
- 游戏程序位于 `client/CA.exe`。
- 本地服务端位于 `server/`。
- 随包提供 Java 运行环境 `runtime/bin/java.exe`。
- `CA.exe` 是 PE32、Intel i386 的 32 位 Windows GUI 程序，大小约 7.3 MB。

## 原版启动过程

1. `Start.cmd` 只负责调用 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start.ps1"`。
2. `Start.ps1` 使用随包的 `runtime/bin/java.exe`，以 `server/classes;server/lib/*` 为 classpath 启动 `bnbemu.MainKt`。
3. 它通过 `Get-CimInstance` 检查已有进程，并通过 `Get-NetTCPConnection` 检查服务端端口是否监听。
4. 服务端启动后才运行 `client/CA.exe`。
5. `Stop.ps1` 同样依赖 `Get-CimInstance` 和 `Stop-Process`。

## 原版启动链的 Windows 验证

GitHub Actions 在 Windows Server 2025 上下载并校验原版整合包，执行原版 `Start.ps1 -ServerOnly`，成功监听本地端口 3838 和 47611，随后调用 `Stop.ps1` 关闭服务端。这证明整合包的服务端启动链在原生 Windows 环境可正常工作；它不代表客户端 GUI 已被自动测试，也不代表 Winlator 兼容。

## 对 Winlator 的意义

Winlator 基于 Wine 的 Windows 兼容环境。原版入口并不是直接运行游戏，而是先要求 PowerShell，再使用 Windows 进程/网络管理 cmdlet。若该环境没有可用的 PowerShell 或对应 cmdlet，点击 `Start.cmd` 可能无法启动；只运行 `CA.exe` 又会缺少先行启动的本地服务端。

这是一条有证据支持的排查方向，但并不证明它就是用户手机上无响应的唯一原因。还需要确认随包 Java 运行时在该 Winlator 容器中的兼容情况，并进行真实安卓设备测试。

## 实验性替代入口

本仓库提供 [Start-Winlator.bat](Start-Winlator.bat)，尝试绕过 PowerShell：直接启动随包 Java 服务端，等待 15 秒，再启动原版客户端。将该文件复制到整合包根目录（与 `Start.cmd` 同一层）后，在 Winlator 中运行。

**限制：** 该 BAT 尚未在真实安卓手机上验证；固定等待时间不能保证服务端一定启动成功；也不能保证 Winlator 能运行随包 Java 或原版 x86 客户端。它是用于定位问题的实验脚本，不是已验证的 Android 移植。
