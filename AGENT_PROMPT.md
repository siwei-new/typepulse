# 让 AI 帮你装 TypePulse

不想自己一步步操作，把下面这整段复制给你的 AI 助手（Claude Code、Cursor、ChatGPT、豆包都行），它会照着做完。

---

## 复制这段

```
我要在这台 Mac 上装 TypePulse —— 一个开源的语音输入工具（按右 Command 说话，说完自动整理成文字落进光标处）。

请严格按下面的步骤做，遇到必须我本人点击的地方，停下来告诉我点哪里，然后等我确认再继续。

【最终目标】
~/Applications/TypePulse.app 装好、开机自启，系统设置里有一项叫 TypePulse 的「辅助功能」权限，按右 Command 就能用。

【第一步：优先用官方预构建包】
1. 去 https://github.com/siwei-new/typepulse/releases 下载最新的 TypePulse.zip
2. 解压，把 TypePulse.app 放到 ~/Applications/
3. 去掉隔离属性：xattr -dr com.apple.quarantine ~/Applications/TypePulse.app
4. 写开机自启 ~/Library/LaunchAgents/com.typepulse.agent.plist：
     Label = com.typepulse.agent
     ProgramArguments = ["/Users/<用户名>/Applications/TypePulse.app/Contents/MacOS/TypePulse"]
     RunAtLoad = true
     KeepAlive = { SuccessfulExit = false }
     ThrottleInterval = 10
     StandardOutPath / StandardErrorPath 指到 ~/.voiceinput/stdout.log / stderr.log
   然后 launchctl bootout gui/$(id -u)/com.typepulse.agent 2>/dev/null; launchctl bootstrap gui/$(id -u) <上面的 plist>
5. 完事后跳到「第三步：授权」。

【第二步：只有在 Release 下载不了时才自己构建】
1. git clone https://github.com/siwei-new/typepulse.git && cd typepulse
2. mkdir -p ~/.voiceinput && cp voice_input.py ~/.voiceinput/ && cp config.example.json ~/.voiceinput/config.json && chmod 600 ~/.voiceinput/config.json
3. cd ~/.voiceinput && python3 -m venv venv && ./venv/bin/pip install -r <项目路径>/requirements.txt && ./venv/bin/pip install pyinstaller
4. 打包（必须打包，不能直接 python 跑）：
   ~/.voiceinput/venv/bin/pyinstaller --noconfirm --windowed --name TypePulse \
     --icon <项目路径>/assets/TypePulse.icns \
     --osx-bundle-identifier com.typepulse.app --paths ~/.voiceinput \
     --hidden-import objc --hidden-import Quartz --hidden-import AppKit \
     --hidden-import ApplicationServices --hidden-import sounddevice --hidden-import PyObjCTools \
     ~/.voiceinput/voice_input.py
5. PlistBuddy 往 dist/TypePulse.app/Contents/Info.plist 加：
     LSUIElement = true
     NSMicrophoneUsageDescription = "TypePulse 需要用麦克风把你说的内容转成文字。"
     NSAppleEventsUsageDescription = "TypePulse 需要模拟粘贴，把文字送到当前光标处。"
   然后 codesign --force --deep -s - dist/TypePulse.app，再 cp -R 到 ~/Applications/
6. 按第一步第 4 点写 launchd。

【第三步：授权 —— 三项，都要】
最简单的方式：点菜单栏波形图标 →「权限设置…」，窗口里三行，每行点「去开启…」，开完变绿。
  1. 辅助功能（读光标位置）：列表里有没有 TypePulse？没有就点 ＋ 从「应用程序」加一次，然后打开开关。可能要输一次指纹/密码。
  2. 麦克风（录音）：第一次录音会自动弹「TypePulse 想访问麦克风」，点允许；没弹就去「隐私与安全性 → 麦克风」打开开关。
  3. 自动化（模拟 ⌘V 粘贴）：在「隐私与安全性 → 自动化」里打开 TypePulse 下面的开关。
不用管「输入监控」——那是另一套机制，这个工具不用。

【第四步：填 Key】
打开 ~/Applications/TypePulse.app（双击），屏幕中间会自动弹出设置窗口，我把两个 Key 粘进去。
如果没弹，说明 ~/.voiceinput/config.json 里已经有 Key 了。

【第五步：验证】
launchctl kickstart -k gui/$(id -u)/com.typepulse.agent
然后看 ~/.voiceinput/voiceinput.log 最新几行，必须满足：
  · 有一行「服务启动」
  · 有一行「辅助功能授权=True，监听就绪」
  · 有一行「按键监听已挂上(NSEvent)」
三条都有，说明装好了。

【坑，别踩】
· 不要用"python 直接跑 + launchd"交付：授权列表里会显示成 python，看起来像半成品，而且开机自启会因为没有 TCC 权限而失效。
· 授权对象必须是 TypePulse.app；如果列表里是 python，说明没打包。
· 日志里一直「辅助功能授权=False」，就是第三步开关没打开，不要改代码。
· 提示「已有实例在运行」，删掉 ~/.voiceinput/run.lock 再重启。
· launchctl bootstrap 报错，先 bootout 同一个 label 再 bootstrap。
```

---

## 两个 Key 还是要你自己申请

Agent 没法替你去注册账号。

- 阿里云百炼（语音识别）：<https://bailian.console.aliyun.com/> → 右上角 **API-KEY**
- DeepSeek（文字整理）：<https://platform.deepseek.com/api_keys>

---

## 为什么一定要打包成 App

macOS 的权限是记在**真正运行的那个可执行文件**上的。直接 `python voice_input.py` 跑，系统设置里会多出一条叫 `python` 的授权项——用户看到会觉得这软件没做完；而且下次换台机器、换个 Python，权限全丢。

打包成 `.app` 之后，权限记在 `TypePulse` 身上，有名字、有图标，才像个正常软件，也才能开机自启。
