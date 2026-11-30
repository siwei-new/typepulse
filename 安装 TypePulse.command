#!/bin/bash
# TypePulse 一键安装器（macOS）
#
# 做四件事：准备运行环境 → 打包成 TypePulse.app → 登记开机自启 → 引导你授权
# 全程不需要命令行基础，双击就能跑。

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
BASE="$HOME/.voiceinput"
APP_DIR="$HOME/Applications"
APP="$APP_DIR/TypePulse.app"
PLIST="$HOME/Library/LaunchAgents/com.typepulse.agent.plist"
LABEL="com.typepulse.agent"

echo "════ TypePulse 安装 ════"
echo

# ── 1. 运行目录 ──────────────────────────────
echo "① 准备运行目录 $BASE ..."
mkdir -p "$BASE"
cp "$ROOT/voice_input.py" "$BASE/voice_input.py"
if [ ! -f "$BASE/config.json" ]; then
    cp "$ROOT/config.example.json" "$BASE/config.json"
    chmod 600 "$BASE/config.json"
    echo "   已生成配置文件，稍后需要填两个 API Key"
else
    echo "   已有配置文件，保留不动"
fi

# ── 2. Python 环境 ───────────────────────────
echo "② 准备 Python 环境（首次会装依赖，约 1-2 分钟）..."
cd "$BASE"
if [ ! -x "$BASE/venv/bin/python" ]; then
    python3 -m venv venv
fi
"$BASE/venv/bin/pip" install -q --upgrade pip 2>/dev/null || true
"$BASE/venv/bin/pip" install -q -r "$ROOT/requirements.txt"
"$BASE/venv/bin/pip" install -q pyinstaller

# ── 3. 打包成 App ────────────────────────────
echo "③ 打包 TypePulse.app（约 1 分钟）..."
cd "$ROOT"
rm -rf build dist TypePulse.spec
"$BASE/venv/bin/pyinstaller" --noconfirm --windowed --clean \
    --name TypePulse \
    --icon "$ROOT/assets/TypePulse.icns" \
    --osx-bundle-identifier com.typepulse.app \
    --paths "$BASE" \
    --hidden-import objc \
    --hidden-import Quartz \
    --hidden-import AppKit \
    --hidden-import ApplicationServices \
    --hidden-import sounddevice \
    --hidden-import PyObjCTools \
    "$BASE/voice_input.py" >/dev/null 2>&1

PB=/usr/libexec/PlistBuddy
$PB -c "Add :LSUIElement bool true" dist/TypePulse.app/Contents/Info.plist 2>/dev/null || true
$PB -c "Add :CFBundleDisplayName string TypePulse" dist/TypePulse.app/Contents/Info.plist 2>/dev/null || true
$PB -c "Add :NSMicrophoneUsageDescription string TypePulse 需要麦克风录制语音，录音只在内存中。" dist/TypePulse.app/Contents/Info.plist 2>/dev/null || true
$PB -c "Add :NSAppleEventsUsageDescription string TypePulse 需要模拟粘贴，把文字写进当前输入框。" dist/TypePulse.app/Contents/Info.plist 2>/dev/null || true
codesign --force --deep --sign - dist/TypePulse.app 2>/dev/null || true

mkdir -p "$APP_DIR"
rm -rf "$APP"
cp -R dist/TypePulse.app "$APP"
echo "   已装到 $APP"

# ── 4. 开机自启 ──────────────────────────────
echo "④ 登记开机自启..."
cat > "$PLIST" <<PLIST_END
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
    <key>StandardOutPath</key><string>$BASE/stdout.log</string>
    <key>StandardErrorPath</key><string>$BASE/stderr.log</string>
</dict>
</plist>
PLIST_END

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$BASE/run.lock"
launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null || true

# ── 5. 引导授权 ──────────────────────────────
echo "⑤ 打开授权面板..."
open -R "$APP"
open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"

cat <<'TIP'

──────────────────────────────────────────────
还差最后一步，需要你手动点（系统规定）：

  辅助功能：点左下角 ＋ 号，选 Finder 里高亮的 TypePulse，然后把开关打开
  （只需要这一项，不用管"输入监控"；麦克风会在第一次说话时自己弹窗）

──────────────────────────────────────────────
TIP
read -r -p "  授权完成后按回车，我验证一下..."

launchctl kickstart -k "gui/$(id -u)/$LABEL" 2>/dev/null || true
sleep 5
if pgrep -f "TypePulse.app/Contents/MacOS" >/dev/null && \
   grep -q "辅助功能授权=True" <(tail -12 "$BASE/voiceinput.log"); then
    echo
    echo "✅ 安装完成，服务已在跑，并会在每次开机时自动启动。"
    echo "   下一步：双击「设置 API Key.command」填入两个 Key，就能用了。"
else
    echo
    echo "⚠️ 还没拿到权限，多半是辅助功能开关没打开。"
    echo "   去 系统设置 → 隐私与安全性 → 辅助功能，把 TypePulse 打开，"
    echo "   等两秒就会自己生效；还不行就看 $BASE/voiceinput.log 最新几行。"
fi
echo
read -r -p "按回车关闭窗口"
