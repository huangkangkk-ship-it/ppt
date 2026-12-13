# 原版 Windows 客户端启动链检查

本报告来自 GitHub Actions 对上游 Release 包的只读检查。CI 下载并校验了整合包，但没有把原版游戏二进制或资源重新上传到本仓库。

## 已确认的包结构

- 根目录有 `Start.cmd`、`Start.ps1`、`Stop.cmd`、`Stop.ps1`。
- 游戏程序位于 `client/CA.exe`。
- 本地服务端位于 `server/`。
- 随包提供 Java 运行环境 `runtime/bin/java.exe`，经 PE 检查为 **Windows x64（PE32+）**；游戏 `CA.exe` 则为 **Windows x86（PE32）**。在 ARM64 安卓上通过 Winlator 运行时，Java 需要 Box64，32 位客户端还需要相应的 x86/WoW64 兼容支持。
- `CA.exe` 是 PE32、Intel i386 的 32 位 Windows GUI 程序，大小约 7.3 MB。

## 客户端二进制依赖审查

对上游 Release 包进行 SHA-256 校验后，CI 只提取并检查了文件头和 DLL 导入表，没有把游戏二进制或资源上传到仓库：

- `client/CA.exe`：PE32、Intel i386、Windows GUI。
- `runtime/bin/java.exe`：PE32+、x86-64、Windows 控制台程序。
- 客户端目录中的 `D3D9.dll`、`d3dx9_30.dll`、`binkw32.dll`、`nmco3.dll`、`DWK.dll`、`Mss32.dll`、`ijl15.dll` 等 DLL 均为 32 位 PE。
- `CA.exe` 的静态导入包含 `DDRAW.dll`、`DINPUT8.dll`、`WINMM.dll`、`WS2_32.dll` 等。整合包还包含本地 `D3D9.dll` 和 `d3dx9_30.dll`，所以仅凭静态导入表不能断定游戏最终采用哪一种图形渲染路径。

由此确认，Winlator 容器必须同时满足 x64 Java 与 x86 客户端/DLL 的兼容要求。启动器现在会在启动前检查关键客户端 DLL 是否齐全，避免因漏解压依赖而直接闪退。

## 本机服务器地址审查

CI 对原版 Release 包中的地址字段做了只读检查：

- `client/multisvr.ssd` 偏移 `0x2E` 的 IPv4 字段为 `127.0.0.1`。
- `CA.exe` 与 `nmconew.dll` 中也能找到本机回环地址项。
- 上游 `NetConfig` 默认绑定 `0.0.0.0`，并在默认自动模式下根据每条客户端连接的本地 IPv4 地址生成回传地址。

因此，同一 Winlator 容器中的本地服务端和原版客户端可以先直接使用默认回环地址；本地启动不需要执行依赖 PowerShell 的“修改服务器地址”脚本。地址数据审查报告由 CI 生成：[GitHub Actions #49084840928](https://github.com/huangkangkk-ship-it/ppt/actions/runs/49084840928)。

## 原版启动过程

1. `Start.cmd` 只负责调用 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start.ps1"`。
2. `Start.ps1` 使用随包的 `runtime/bin/java.exe`，以 `server/classes;server/lib/*` 为 classpath 启动 `bnbemu.MainKt`。
3. 它通过 `Get-CimInstance` 检查已有进程，并通过 `Get-NetTCPConnection` 检查服务端端口是否监听。
4. 服务端启动后才运行 `client/CA.exe`。
5. `Stop.ps1` 同样依赖 `Get-CimInstance` 和 `Stop-Process`。

## Windows 启动链验证

GitHub Actions 在 Windows Server 2025 上下载并校验原版整合包，执行原版 `Start.ps1 -ServerOnly`，成功监听本地端口 3838 和 47611，随后调用 `Stop.ps1` 关闭服务端。

后续又把本仓库的 `Start-Winlator.bat` 复制到同一整合包根目录，以 `/serveronly` 模式启动。CI 成功执行批处理入口，等待 TCP 3838、4848、4849、47611 全部监听后正常退出；外部检查同时确认 UDP 3839、4849、4151–4160 全部监听。独立静态检查也验证了完整 DLL 预检、端口轮询和缺少 Java 时的失败提示。最近一次通过：[GitHub Actions #49085882227](https://github.com/huangkangkk-ship-it/ppt/actions/runs/49085882227)。

这证明 BAT 的服务端启动路径在原生 Windows 环境可以工作；它不代表 Winlator 的 Wine 兼容层已通过测试，也不代表客户端 GUI 已显示或能够登录。

## Linux 服务端构建验证

独立的云端构建工作流运行上游回归测试并生成便携服务端目录包。GitHub Actions 随后直接启动该构建包，确认 TCP 3838、4848、4849、47611，以及 UDP 3839、4849、4151–4160 均已成功监听。最近一次完整测试通过：[GitHub Actions #49086605566](https://github.com/huangkangkk-ship-it/ppt/actions/runs/49086605566)。

这项测试验证 Linux 服务端构建包可启动及其监听端口，不代表 Android 设备已运行该 Linux 包，也不替代 Winlator Windows 客户端测试。

## 对 Winlator 的意义

Winlator 基于 Wine 的 Windows 兼容环境。原版入口并不是直接运行游戏，而是先要求 PowerShell，再使用 Windows 进程/网络管理 cmdlet。若该环境没有可用的 PowerShell 或对应 cmdlet，点击 `Start.cmd` 可能无法启动；只运行 `CA.exe` 又会缺少先行启动的本地服务端。

这是一条有证据支持的排查方向，但并不证明它就是用户手机上无响应的唯一原因。还需要确认随包 Java 运行时在该 Winlator 容器中的兼容情况，并进行真实安卓设备测试。

## 实验性替代入口

本仓库提供 [Start-Winlator.bat](Start-Winlator.bat)，尝试绕过 PowerShell：先运行随包 x64 Java 做预检，再启动本地服务端，并等待 TCP 3838、4848、4849、47611 四个端口全部监听后启动原版客户端；Windows CI 另行检查 UDP 3839、4849、4151–4160。将该文件复制到整合包根目录（与 `Start.cmd` 同一层）后，在 Winlator 中运行。服务端输出记录在 `logs/winlator-server.log`。

**限制：** 该 BAT 尚未在真实安卓手机上验证；端口检测只能确认服务端网络监听，不能证明游戏客户端 GUI 已成功渲染或已登录。Winlator 必须能运行随包 Windows x64 Java 和 32 位 x86 客户端。它是用于定位问题的实验脚本，不是已验证的 Android 移植。
