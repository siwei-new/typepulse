#!/bin/bash
# TypePulse 配置向导：两个 Key 粘贴进去就行，不用碰命令行

BASE="$HOME/.voiceinput"
CFG="$BASE/config.json"
PY="$BASE/venv/bin/python"

if [ ! -f "$CFG" ]; then
    osascript -e 'display dialog "还没安装好。请先双击「安装 TypePulse.command」。" buttons {"好"} with title "TypePulse"'
    exit 1
fi

# 读出已有的值，作为输入框默认文本
cur_aliyun=$("$PY" -c "import json;print(json.load(open('$CFG')).get('aliyun_key',''))" 2>/dev/null)
cur_deepseek=$("$PY" -c "import json;print(json.load(open('$CFG')).get('deepseek_key',''))" 2>/dev/null)

aliyun=$(osascript <<EOF
display dialog "① 阿里云百炼 API Key（语音识别用）
申请地址：bailian.console.aliyun.com → 右上角 API-KEY

直接粘贴到这里：" default answer "$cur_aliyun" with title "TypePulse 设置 1/2" buttons {"取消", "下一步"} default button "下一步"
EOF
) || exit 0
aliyun=$(echo "$aliyun" | sed 's/^text returned://')

deepseek=$(osascript <<EOF
display dialog "② DeepSeek API Key（文字整理用）
申请地址：platform.deepseek.com/api_keys

直接粘贴到这里：" default answer "$cur_deepseek" with title "TypePulse 设置 2/2" buttons {"取消", "完成"} default button "完成"
EOF
) || exit 0
deepseek=$(echo "$deepseek" | sed 's/^text returned://')

if [ -z "$aliyun" ] || [ -z "$deepseek" ]; then
    osascript -e 'display dialog "两个 Key 都需要填写，没有保存。" buttons {"好"} with title "TypePulse"'
    exit 1
fi

"$PY" - "$CFG" "$aliyun" "$deepseek" <<'PY'
import json, sys, os
cfg_path, a, d = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(cfg_path))
cfg["aliyun_key"] = a.strip()
cfg["deepseek_key"] = d.strip()
cfg.setdefault("deepseek_model", "deepseek-chat")
cfg.setdefault("hotkey_keycode", 54)
cfg.setdefault("hotkey_name", "右 Command")
cfg.setdefault("sound", True)
with open(cfg_path, "w") as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)
os.chmod(cfg_path, 0o600)
print("written")
PY

chmod 600 "$CFG"

# 重启服务让新 Key 生效
launchctl kickstart -k "gui/$(id -u)/com.typepulse.agent" 2>/dev/null || true
sleep 2

osascript -e 'display dialog "已保存，服务已重启。

现在打开任意输入框，按住右 Command 说一句话试试。
说完松手，1-2 秒文字就会出现在光标处。" buttons {"好"} with title "TypePulse ✅"'
