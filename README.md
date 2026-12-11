# PopTag 安卓迁移工作区

本仓库用于推进 [Fish0731/PopTag](https://github.com/Fish0731/PopTag) 的安卓可玩化研究。所有改动只在本仓库进行，不修改上游原仓库。

## 当前进度

- 已确认上游包含 Windows 原生客户端（CA.exe、DLL、资源）和 Kotlin/Netty 服务端。
- 已添加 GitHub Actions 云端构建工作流：`.github/workflows/cloud-build.yml`。
- 已添加安卓迁移技术状态说明：`android/README.md`。
- **目前还没有可安装的 Android APK，也没有可直接游玩的网页客户端。**

## 云端构建

打开本仓库的 [Actions](https://github.com/huangkangkk-ship-it/ppt/actions)，选择 **Cloud build PopTag server** 工作流。构建成功后，在对应运行记录的 Artifacts 中下载 `PopTag-Server-Linux`。

这只是 Linux 服务端构建包，不是 Android 客户端，也不会自动提供 24 小时在线服务器。

## 下一阶段

1. 先验证云端服务端构建是否通过。
2. 评估原版 Windows 客户端在 Android 兼容层的可运行性。
3. 如果兼容层不可用，再开展真正的 Android 客户端移植（协议、资源、渲染、输入和音频）。
4. 以安卓手机实际登录、大厅、建房和对局作为验收标准。

## 重要限制

原仓库没有可直接编译的 Android 客户端源码。不能将 CA.exe 直接转换成 APK，也不能用一个 WebView 空壳冒充完整移植。GitHub Actions 是临时构建环境，不是持续运行的游戏服务器。

版权属于原权利人；未经许可不公开重新分发原版客户端及受保护资源。
