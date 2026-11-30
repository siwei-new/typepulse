#!/bin/bash
# TypePulse 开机自启安装器（双击运行）
#
# 关键点：macOS 的键盘监听权限是记在「真正运行的那个程序」上的。
# TypePulse 真正跑的是 ~/.voiceinput/venv/bin/python，
# 所以要在系统设置里给这个 python 授权，而不是给某个 App 授权。

set -e
BASE="$HOME/.voiceinput"
PY="$BASE/venv/bin/python"
PLIST="$HOME/Library/LaunchAgents/com.typepulse.agent.plist"
LABEL="com.typepulse.agent"

if [ ! -x "$PY" ]; then
    echo "没找到 $PY，请先按 README 完成安装。"
    read -r -p "按回车退出"
    exit 1
fi

echo "① 写入开机自启配置..."
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PLIST_END
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$PY</string>
        <string>$BASE/voice_input.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>$BASE</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <dict><key>SuccessfulExit</key><false/></dict>
    <key>ThrottleInterval</key>
    <integer>10</integer>
    <key>ProcessType</key>
    <string>Interactive</string>
    <key>EnvironmentVariables</key>
    <dict><key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin</string></dict>
</dict>
</plist>
PLIST_END

echo "② 登记到 launchd..."
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$BASE/run.lock"
launchctl bootstrap "gui/$(id -u)" "$PLIST" 2>/dev/null || true

echo "③ 打开授权面板..."
open -R "$PY"
open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"

cat <<'TIP'

────────────────────────────────────────────
还需要你手动点几下（系统规定，脚本代替不了）：

1. 「辅助功能」列表里点左下角 ＋
   把 Finder 里刚高亮的那个 python 拖进去，开关打开
2. 左侧切到「输入监控」，把同一个 python 再拖进去，开关打开
3. 麦克风不用手动加 —— 第一次说话时系统会自己弹窗，点允许即可

如果列表里已经有 python，直接把开关拨开就行，别重复添加。
────────────────────────────────────────────
TIP

read -r -p "授权完成后按回车，验证一次..."

launchctl kickstart -k "gui/$(id -u)/$LABEL" 2>/dev/null || true
sleep 5

if pgrep -f "voice_input.py" >/dev/null && ! tail -2 "$BASE/voiceinput.log" | grep -q "无法创建按键监听"; then
    echo "✅ 成功：服务已在跑，且已登记为开机自启。"
    echo "   以后重启电脑它会自己起来，不用再开这个脚本。"
else
    echo "⚠️ 还没通。看一眼 $BASE/voiceinput.log 最新几行，"
    echo "   如果写「无法创建按键监听」，说明 python 的权限还没打开。"
fi
read -r -p "按回车关闭"
