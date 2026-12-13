# 在 Android / Winlator 中启动 PopTag

## 当前路线

先复用上游 Windows 完整整合包，在 Winlator 中运行原版客户端；这比从零重写图形、音频、动画、协议和触控系统现实得多。此方案不是 APK，也尚未通过用户手机实测。

## Winlator 版本

建议使用官方仓库当前稳定版 **Winlator 11.3.0**，不要从第三方整合站下载：  
https://github.com/brunodev85/winlator/releases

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
- 启动器先检查文件和客户端 DLL，再启动本地服务端；只有 TCP 3838、4848、4849、47611 全部监听后才启动游戏客户端。云端 Windows 测试还会核对 UDP 3839、4849、4151–4160。服务端日志位于游戏根目录的 `logs/winlator-server.log`。
- 端口监听成功不等于游戏窗口一定能显示。图形 API、DirectX 转译、分辨率、音频和输入映射仍需实机调试。

## 本机服务器地址已核实

CI 检查了原版 Release 包中的客户端地址数据：

- `client/multisvr.ssd` 的 IPv4 字段（偏移 `0x2E`）已经是 `127.0.0.1`。
- `client/CA.exe` 和 `client/nmconew.dll` 也包含 `127.0.0.1` 的本机地址项。
- 服务端默认绑定 `0.0.0.0`，并会根据客户端 TCP 连接的本地地址确定回传地址。

所以，**本地单机启动时不需要运行“修改服务器地址”工具，也不要把客户端地址改成手机 Wi-Fi 的局域网 IP**。只要服务端和客户端都在同一个 Winlator 容器内，先保持原版地址即可。原版修改地址工具依赖 PowerShell，本地启动流程不需要它。

## 根据客户端真实依赖确定的容器设置

CI 已读取原版 `client/CA.exe` 的 PE 导入表（只检查，不上传客户端程序）。它是 **32 位 Windows GUI 程序**，直接导入的系统 DLL 包含 `DDRAW.dll`、`DINPUT8.dll`、`WINMM.dll`、`USER32.dll`、`GDI32.dll`、`WS2_32.dll`；另外还依赖包内的 `binkw32.dll`、`nmco3.dll`、`DWK.dll`、`mss32.dll`、`ijl15.dll` 等组件。

因此，第一次建容器建议按这个顺序：

1. 使用 64 位 ARM 手机对应的 Winlator 官方版本，并新建 64 位容器。
2. 若容器有 **WoW64** 选项，保持启用；客户端是 x86，随包 Java 是 x86-64，两个都要能运行。
3. 图形驱动先选 Adreno 对应的 **Turnip**。
4. 分辨率先用 **800×600**，先求能显示，再提高分辨率。
5. 图形转译先保持容器默认值，不要一开始就叠加 DXVK、额外 DLL 或注册表补丁。当前 PE 导入表确认它使用 DirectDraw（`DDRAW.dll`），但导入表本身不能证明它实际选择的是 DirectDraw 软件渲染还是其他渲染路径。

如果 Java 版本检查成功、服务端端口已监听，但游戏仍黑屏或闪退，再单独测试 DirectDraw 兼容方案。**CnC-DDraw 只适用于使用 DirectDraw 软件渲染的游戏，并不支持 Direct3D 游戏**；只有确认渲染路径适用时才尝试，不要直接覆盖原版文件。详见 [CnC-DDraw 官方说明](https://github.com/FunkyFr3sh/cnc-ddraw)。

## 故障反馈时只需收集

- Winlator 版本和容器预设；
- Java 版本检查是否成功；
- `logs/winlator-server.log` 最后约 80 行；
- 游戏窗口是否出现，是否能到登录界面。

不要把游戏客户端、资源包或账号数据上传到本仓库。上游游戏资源及程序的权利归原权利人。
