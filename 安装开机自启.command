#!/bin/bash
# TypePulse 开机自启安装器
# 双击运行。做三件事：生成 TypePulse.app、登记 launchd、打开授权面板。
# 之所以要包成 App：macOS 只给「应用」发辅助功能权限，
# 直接让 launchd 跑 python，永远拿不到键盘监听权限。

set -e
BASE="$HOME/.voiceinput"
APP="$HOME/Applications/TypePulse.app"
PLIST="$HOME/Library/LaunchAgents/com.typepulse.agent.plist"
LABEL="com.typepulse.agent"

if [ ! -x "$BASE/venv/bin/python" ]; then
    echo "没找到 $BASE/venv/bin/python，请先按 README 完成安装。"
    read -r -p "按回车退出"
    exit 1
fi

echo "① 生成 App 包..."
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources" "$HOME/Library/LaunchAgents"

cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>TypePulse</string>
    <key>CFBundleDisplayName</key><string>TypePulse</string>
    <key>CFBundleIdentifier</key><string>com.typepulse.app</string>
    <key>CFBundleVersion</key><string>1.0</string>
    <key>CFBundleShortVersionString</key><string>1.0</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleExecutable</key><string>TypePulse</string>
    <key>LSMinimumSystemVersion</key><string>12.0</string>
    <key>LSUIElement</key><true/>
    <key>NSMicrophoneUsageDescription</key>
    <string>TypePulse 需要麦克风权限来录制语音，录音只在内存中，识别完即丢弃。</string>
    <key>NSAppleEventsUsageDescription</key>
    <string>TypePulse 需要模拟粘贴快捷键，把识别结果写入当前输入框。</string>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST

cat > "$APP/Contents/MacOS/TypePulse" <<'SH'
#!/bin/bash
cd "$HOME/.voiceinput" || exit 1
exec "$HOME/.voiceinput/venv/bin/python" "$HOME/.voiceinput/voice_input.py"
SH
chmod +x "$APP/Contents/MacOS/TypePulse"

echo "② 本地签名..."
codesign --force --deep --sign - "$APP" 2>/dev/null || true

echo "③ 登记开机自启..."
cat > "$PLIST" <<PLIST2
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>$LABEL</string>
    <key>ProgramArguments</key>
    <array><string>$APP/Contents/MacOS/TypePulse</string></array>
    <key>WorkingDirectory</key><string>$BASE</string>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
    <key>ThrottleInterval</key><integer>10</integer>
    <key>ProcessType</key><string>Interactive</string>
</dict>
</plist>
PLIST2

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null || true

echo "④ 打开授权面板..."
open -R "$APP"
open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"

cat <<'TIP'

────────────────────────────────────────────
还需要你手动点三下（系统规定，脚本代替不了）：

1. 在弹出的「辅助功能」面板里点左下角 ＋
   选中刚刚在 Finder 里高亮的 TypePulse，打开
2. 左侧切到「输入监控」，同样点 ＋ 添加 TypePulse
3. 左侧切到「麦克风」，确认 TypePulse 已勾选

做完后回到终端按回车，我会重启一次服务验证。
────────────────────────────────────────────
TIP

read -r -p "授权完成后按回车继续..."

launchctl kickstart -k "gui/$(id -u)/$LABEL" 2>/dev/null || true
sleep 4
if pgrep -f "voice_input.py" >/dev/null; then
    echo "✅ 已启动，且已登记为开机自启。以后重启电脑它会自己起来。"
else
    echo "⚠️ 进程没起来，检查权限是否给全，或看 $BASE/stderr.log"
fi
read -r -p "按回车关闭"
