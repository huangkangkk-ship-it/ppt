# Android client feasibility and next implementation steps

## What the upstream repository actually contains

The upstream Git tree contains:
- Kotlin/Netty server source under `server/`, including packet codecs, opcodes, login/lobby/room handlers, battle state, AI and extensive server regression tests.
- Protocol mapping YAML files for multiple client versions.
- Reverse-engineering and client-repair scripts.
- **No client source tree, no Android Gradle project, no browser client, and no native client source files.**

The upstream README identifies the playable client as a Windows package distributed separately in the GitHub Release asset `PopTag-2010-LAN-Local-20261210.7z` (about 351 MB). The source repository itself does not contain the client binaries or the game resource archive.

## Consequence

A server JAR is not a game. It handles network protocol and game state, but it does not render the game screen, play client audio, decode the proprietary resource archive, or handle touch input.

A true Android port requires one of these routes:

1. **Compatibility route:** run the Windows client under a Windows compatibility layer on Android, configure it to connect to a reachable server, then add touch controls. This route reuses the original rendering and resources, but must be tested on an actual Android device and is not guaranteed to work.
2. **Native reimplementation route:** implement the client from scratch using the documented/reverse-engineered protocol and resource formats. This requires a renderer, animation system, resource decoder, sound system, lobby/room UI, gameplay input and extensive protocol compatibility testing. The current repository does not contain enough client-side assets to reproduce the original appearance by itself.

## What has been verified in this workspace

- GitHub Actions successfully compiled and packaged the upstream Linux server.
- The cloud build artifact is named `PopTag-Server-Linux`.
- This verifies the server build only. It does not verify an Android client, Winlator compatibility, network connectivity from a phone, or playable gameplay.

## Current build/test policy

The cloud workflow runs the upstream Maven regression suite using the same exclusion documented by the upstream release notes (`PassportTest` is excluded because its historical packet capture is missing). It allows one automatic retry for an intermittent failing test, then packages the server and uploads it as an Actions artifact. The project POM targets Java 17, so the workflow now builds with Java 17. One completed run passed all 327 executed tests; another run exposed a failure in `GameOverTest.allMonsterStagesCanClearUsingTheCompactInitialNativeObjectIds`, so the retry is intended to distinguish transient test instability from a repeatable defect.

## No false completion claims

Do not label the project as an Android port until a real Android device can launch the client, log in, reach the lobby, create/join a room, and complete a playable match. Do not publish the upstream game's proprietary client/resource bundle from this repository without permission.
