# PopTag Android 迁移工作区

本仓库用于把 [Fish0731/PopTag](https://github.com/Fish0731/PopTag) 适配到 Android 手机。原仓库保持不变，所有迁移代码和实验放在这里。

## 当前结论

PopTag 不是纯 Java 游戏：原版客户端是 Windows 原生程序（CA.exe 及 DLL/资源文件），仓库没有可直接构建 Android 客户端的完整源码。因此不能把原版客户端直接编译成 APK，也不能用一个 WebView 壳代替真正移植。

采用分阶段方案：

1. **Android/Termux 服务端验证**：在 ARM64 Android 上构建并运行原仓库 Kotlin 服务端，验证 Netty、UDP 中继和本地回环连接。
2. **客户端运行验证**：评估现有 Winlator/Wine 环境运行原版客户端的可行性，记录图形、声音、网络和触控问题。
3. **Android 操作层**：在确认客户端可稳定运行后，再实现启动器/触控适配；只有当技术条件允许时才打包 APK。
4. **真实设备验收**：以安卓手机实际登录、进大厅、开房、进入对局为准，不以“能编译”冒充“能玩”。

## 当前状态

- [x] 确认目标原仓库与 Android 迁移限制
- [x] 建立独立迁移工作仓库
- [ ] 在 Termux ARM64 上构建服务端
- [ ] 验证 TCP/UDP 端口与本机联机
- [ ] 验证原版客户端在手机上的运行情况
- [ ] 设计触控映射与启动流程
- [ ] 评估原生 APK 的实现边界

## 在 Android 上尝试服务端

先安装 Termux（建议使用 F-Droid/GitHub 官方发行版），然后在 Termux 中执行：

```sh
pkg update -y
pkg install -y git openjdk-17 maven
git clone https://github.com/Fish0731/PopTag.git ~/PopTag-src
cd ~/PopTag-src/server
mvn -DskipTests compile
mvn exec:java
```

服务端能启动不代表客户端已经移植完成。此阶段只验证 Android 能否承载服务端。

## 重要说明

- 不覆盖、不改写原仓库。
- 不提交原版游戏二进制、账号数据、密码或个人存档。
- 保留原项目许可证及第三方组件声明；具体分发客户端资源前需核实授权。
- 不会声称已经生成 APK 或已在手机上实机通过，除非有实际构建和设备测试证据。
