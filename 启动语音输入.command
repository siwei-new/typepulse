#!/bin/bash
cd "$HOME/.voiceinput" || exit 1
PIDS=$(ps -eo pid,command | grep "venv/bin/python voice_input.py" | grep -v grep | awk '{print $1}')
for p in $PIDS; do kill -9 "$p" 2>/dev/null; done
sleep 1
rm -f run.lock
nohup "$HOME/.voiceinput/venv/bin/python" "$HOME/.voiceinput/voice_input.py" >/dev/null 2>&1 &
sleep 2
osascript -e 'display notification "右 Command：点一下开始、再点一下结束=轻度；按住说话松手=深度" with title "TypePulse 已就绪"'
