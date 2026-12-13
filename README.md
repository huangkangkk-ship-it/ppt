# PopTag 安卓迁移工作区

本仓库用于推进 [Fish0731/PopTag](https://github.com/Fish0731/PopTag) 的安卓可玩化研究。所有改动只在本仓库进行，不修改上游原仓库。

## 当前进度

- 已确认上游 Git 源码树不含客户端二进制；可玩的 Windows 客户端与资源位于上游 Release 的约 351 MB 7z 整合包中，包含 x86 `client/CA.exe`、x64 `runtime/bin/java.exe` 和本地服务端。
- 已在 GitHub Actions 云端成功编译、打包上游 Linux 服务端。
- 云端工作流现已先运行上游服务端回归测试，再实际启动打包后的 Linux 服务端，检查 TCP 3838、4848、4849、47611 与 UDP 3839、4849、4151–4160 全部监听成功；最近一次完整验证通过：[GitHub Actions #49086962263](https://github.com/huangkangkk-ship-it/ppt/actions/runs/49086962263)：337 项测试全部通过（1 项瞬时失败在自动重试后通过），随后完整 TCP/UDP 监听测试也通过。
- 构建产物已改为可直接解压的 `PopTag-Server-Linux` 文件结构，不再是内嵌 ZIP 的二次压缩包。
- Winlator BAT 已通过 GitHub Actions 的 Windows 静态检查，并在原版整合包中成功启动服务端、验证全部 TCP 3838、4848、4849、47611 和 UDP 3839、4849、4151–4160 监听；现在还会预检客户端全部关键 DLL 是否齐全。CI 对原版客户端进行了 PE 架构和 DLL 导入审查：CA.exe 与客户端 DLL 为 x86，随包 Java 为 x64；另确认原版客户端默认地址为 127.0.0.1，本地同容器启动无需 PowerShell 修改地址。以上仍不是 Winlator/安卓实机验证，也未测试客户端 GUI。详见 [启动链审查](android/CLIENT-STARTUP-AUDIT.md) 和 [安卓 Winlator 操作指南](android/WINLATOR-SETUP.md)。
- 已记录客户端缺口与安卓移植路线：见 [客户端可行性分析](android/CLIENT-FEASIBILITY.md)。
- **目前还没有可安装的 Android APK。** `web/` 目录已新增经典泡泡堂风格的登录、游戏大厅、创建房间、等待房间和本地 AI 练习局流程，并保留离线 HTML5 对战原型与部分原版素材。已新增可部署的 WebSocket 大厅服务和网页端连接入口；但公网网关尚未部署，公开网页默认仍为本地演示。在线网关目前只同步大厅和房间状态，不同步实时对局；原版账号与原始 TCP/UDP 协议适配仍未完成。安卓实机兼容性仍待验证。

## 云端构建

打开本仓库的 [Actions](https://github.com/huangkangkk-ship-it/ppt/actions)，选择 **Cloud build PopTag server**。构建成功后，在对应运行记录的 Artifacts 中下载 `PopTag-Server-Linux`。

这只是 Linux 服务端构建包，不是 Android 客户端，也不会自动提供 24 小时在线游戏服务器。Actions Artifacts 默认保留 14 天。若上游测试重试后仍失败，工作流会尽量保留构建包，但最终运行记录仍会标红，不能视为测试通过。

## 安卓客户端下一阶段

上游 Git 树没有客户端源代码、Android 工程或网页客户端。原版客户端和资源另在上游 Release 的 Windows 整合包中。真正移植必须复用兼容层运行原版客户端并验证，或从协议、资源解码、渲染、音频和触控开始重新实现客户端。

最终验收标准：安卓手机实际登录、大厅、建房、进入对局并完成一局游戏。

## 限制

不能将 CA.exe 直接转换成 APK，也不能用 WebView 空壳冒充完整移植。GitHub Actions 是临时构建环境，不是持续运行的游戏服务器。未经许可不公开重新分发原版客户端及受保护资源。
