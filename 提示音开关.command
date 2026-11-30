#!/bin/bash
cd "$HOME/.voiceinput"
RESULT=$(/usr/bin/python3 - <<'PY'
import json, os
p = os.path.expanduser("~/.voiceinput/config.json")
c = json.load(open(p))
c["sound"] = not c.get("sound", True)
with open(p, "w") as f:
    json.dump(c, f, ensure_ascii=False, indent=2)
print("已关闭" if not c["sound"] else "已开启")
PY
)
PIDS=$(ps -eo pid,command | grep "venv/bin/python voice_input.py" | grep -v grep | awk '{print $1}')
for p in $PIDS; do kill -9 $p 2>/dev/null; done
sleep 1
rm -f run.lock
nohup ./venv/bin/python voice_input.py >/dev/null 2>&1 &
sleep 2
osascript -e "display notification \"提示音${RESULT}，浮窗照常显示\" with title \"语音输入\""
echo "提示音${RESULT}"
