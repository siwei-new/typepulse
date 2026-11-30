# 让 AI 帮你装 TypePulse

不想自己敲命令的话，把下面这一整段复制给你的 AI 助手（Claude Code、Cursor、ChatGPT、豆包、通义都行），它就会照着做完。

前提只有一个：这台电脑是 macOS，并且装了 Python 3（`python3 -V` 能打印版本就行）。

---

## 复制这段

```
我要在这台 Mac 上安装 TypePulse —— 一个开源的语音输入工具（按住右 Command 说话，松手后文字自动整理并落进光标处）。

请你严格按下面步骤执行，遇到必须我本人点击的地方，停下来明确告诉我点哪里。

【目标】
最后我要得到：一个装在 ~/Applications/TypePulse.app 的应用，开机自动启动，系统设置里显示名字 TypePulse，按右 Command 就能用。

【步骤】

1. 拿到代码
   - 如果我已经把项目放在本地，用我的路径；
   - 否则 git clone https://github.com/siwei-new/typepulse.git

2. 准备运行目录
   mkdir -p ~/.voiceinput
   cp voice_input.py ~/.voiceinput/
   cp config.example.json ~/.voiceinput/config.json
   chmod 600 ~/.voiceinput/config.json

3. 建 Python 环境并装依赖
   cd ~/.voiceinput
   python3 -m venv venv
   ./venv/bin/pip install -r <项目路径>/requirements.txt
   ./venv/bin/pip install pyinstaller

4. 打包成 App（关键，别跳过）
   cd <项目路径>
   ~/.voiceinput/venv/bin/pyinstaller --noconfirm --windowed --name TypePulse \
     --icon assets/TypePulse.icns \
     --osx-bundle-identifier com.typepulse.app \
     --paths ~/.voiceinput \
     --hidden-import objc --hidden-import Quartz --hidden-import AppKit \
     --hidden-import ApplicationServices --hidden-import sounddevice \
     ~/.voiceinput/voice_input.py

   然后用 PlistBuddy 往 dist/TypePulse.app/Contents/Info.plist 里加：
     LSUIElement = true
     NSMicrophoneUsageDescription = "TypePulse 需要麦克风录制语音"
     NSAppleEventsUsageDescription = "TypePulse 需要模拟粘贴"
   再 codesign --force --deep --sign - dist/TypePulse.app
   最后 cp -R 到 ~/Applications/

5. 登记开机自启
   写 ~/Library/LaunchAgents/com.typepulse.agent.plist，内容要点：
     ProgramArguments = ~/Applications/TypePulse.app/Contents/MacOS/TypePulse
     RunAtLoad = true
     KeepAlive = { SuccessfulExit = false }
     ThrottleInterval = 10
   然后 launchctl bootout / bootstrap 到 gui/$(id -u)

6. 让我授权（这一步只能我来点）
   打开「系统设置 → 隐私与安全性 → 辅助功能」，告诉我：
   - 点 ＋ 把 TypePulse 加进去并打开开关
   - 切到「输入监控」，同样加 TypePulse
   - 麦克风不用加，第一次说话会自己弹窗
   等我确认后再继续。

7. 验证
   launchctl kickstart -k gui/$(id -u)/com.typepulse.agent
   看 ~/.voiceinput/voiceinput.log 最新几行，必须满足：
   - 出现「服务启动」
   - 出现「辅助功能授权=True」
   - 不出现「无法创建按键监听」

【重要背景，避免走弯路】
- 不要用「python 直接跑 + launchd」的简单方案去交差：那样进程是 python，系统设置的授权列表里显示的是 python，而不是 TypePulse，看起来像半成品。
- 授权对象必须是 TypePulse.app 这个 Mach-O 应用；如果我在列表里看到还是 python，说明第 4 步的打包没生效。
- 如果日志一直报「无法创建按键监听」，就是辅助功能或输入监控没打开，别去改代码。
- 如果提示已有实例在运行，删掉 ~/.voiceinput/run.lock 再重启。
- 如果 launchctl 报 Bootstrap failed，先 launchctl bootout 同一个 label 再 bootstrap。

【最后】
装完后告诉我：
1. 怎么填两个 API Key（阿里云百炼 + DeepSeek）
2. 右 Command 的两种用法（点一下 / 按住）
3. 怎么确认它在工作（看日志哪一行）
```

---

## 两个 Key 还是要你自己去申请

Agent 没法替你去注册账号。申请完把 Key 交给它，或者直接双击项目里的 `设置 API Key.command` 粘贴进去。

- 阿里云百炼（语音识别）：<https://bailian.console.aliyun.com/> → 右上角 API-KEY
- DeepSeek（文字整理）：<https://platform.deepseek.com/api_keys>

---

## 为什么要在提示词里强调"打包成 App"

这是我们自己踩过的坑，写在提示词里能省对方两小时：

macOS 的键盘监听权限是记在**真正运行的那个可执行文件**上的。如果直接用 `python voice_input.py` 跑，系统设置里就会出现一条叫 `python` 的授权项——用户看到会觉得这东西没做完。打包成 `.app` 之后，同样的权限记在 `TypePulse` 上，有名字有图标，才像个正常软件。
