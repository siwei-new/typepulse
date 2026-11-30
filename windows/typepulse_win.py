#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TypePulse for Windows —— 参考实现（实验性，未在 Windows 实机充分验证）

快捷键：右 Ctrl
  轻按一下开始 → 说完再轻按一下结束 = 轻度整理
  按住不放 → 说完松手 = 深度整理

依赖：keyboard sounddevice numpy requests pyperclip
配置：与本文件同目录的 config.json
"""

import base64
import io
import json
import os
import queue
import threading
import time
import wave

import numpy as np
import requests
import sounddevice as sd
import keyboard
import pyperclip
import tkinter as tk

# ------------------------- 基础配置 -------------------------

BASE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(BASE, "config.json")
LOG_PATH = os.path.join(BASE, "typepulse.log")

SR = 16000
HOTKEY = "right ctrl"        # 想换键改这里：right alt / f9 / ctrl+alt+space
HOLD_DEEP = 0.5              # 按住超过这个秒数算深度整理
MAX_SECONDS = 180

cfg = {}
if os.path.exists(CFG_PATH):
    with open(CFG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)

ASR_URL = ("https://dashscope.aliyuncs.com/api/v1/services/"
           "aigc/multimodal-generation/generation")
CHAT_URL = "https://api.deepseek.com/v1/chat/completions"

SYS_LIGHT = (
    "你是转写校对器，不是编辑。只允许做四件事：删除语气词（嗯、啊、那个、就是说、然后呢）、"
    "删除重复的词句、删除说到一半又改口的那半句、补全标点和修正错别字。"
    "除此之外，原文每一个词都必须原样保留：不许换同义词、不许合并或拆分句子、"
    "不许调整语序、不许改句式、不许增加任何内容。直接输出校对后的文本。"
)

SYS_DEEP = (
    "下面是某人的一段口头表达，可能啰嗦、反复改口、逻辑跳跃。请把它重写成清晰、有条理的书面表达："
    "合并重复的说法，删掉自我修正和无意义的口头语，按逻辑顺序重新组织，必要时分点。"
    "只能使用原文已有的信息，不得添加任何事实、数据或观点，不得解释或点评。直接输出正文。"
)


def log(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(time.strftime("%m-%d %H:%M:%S ") + str(msg) + "\n")
    except Exception:
        pass


# ------------------------- 录音 -------------------------

class Recorder:
    def __init__(self):
        self.buf = []
        self.stream = None
        self.t0 = 0.0
        self.level = 0.0
        self.lock = threading.Lock()

    def _cb(self, indata, frames, t, status):
        with self.lock:
            self.buf.append(indata.copy())
            self.level = float(np.abs(indata).max())

    def start(self):
        with self.lock:
            self.buf = []
        self.level = 0.0
        self.t0 = time.time()
        self.stream = sd.InputStream(samplerate=SR, channels=1, dtype="int16",
                                     blocksize=1600, callback=self._cb)
        self.stream.start()

    def stop(self):
        try:
            if self.stream:
                self.stream.stop()
                self.stream.close()
        except Exception:
            pass
        self.stream = None
        with self.lock:
            if not self.buf:
                return None
            audio = np.concatenate(self.buf, axis=0).reshape(-1)
        peak = int(np.abs(audio).max()) if len(audio) else 0
        if peak > 0:
            audio = np.clip(audio.astype(np.float32) * (9000.0 / peak), -32768, 32767)
        return audio.astype(np.int16)


rec = Recorder()


# ------------------------- 接口 -------------------------

def wav_bytes(audio):
    bio = io.BytesIO()
    with wave.open(bio, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(audio.astype(np.int16).tobytes())
    return bio.getvalue()


def asr(wb):
    r = requests.post(
        ASR_URL,
        headers={"Authorization": "Bearer " + cfg["aliyun_key"],
                 "Content-Type": "application/json"},
        json={"model": "qwen3-asr-flash",
              "input": {"messages": [{"role": "user", "content": [
                  {"type": "audio",
                   "audio": "data:audio/wav;base64," + base64.b64encode(wb).decode()}]}]}},
        timeout=60)
    r.raise_for_status()
    d = r.json()
    try:
        return d["output"]["choices"][0]["message"]["content"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        log("识别无有效结果: " + json.dumps(d, ensure_ascii=False)[:300])
        return ""


def polish(text, mode="light"):
    sys_prompt = SYS_DEEP if mode == "deep" else SYS_LIGHT
    r = requests.post(
        CHAT_URL,
        headers={"Authorization": "Bearer " + cfg["deepseek_key"],
                 "Content-Type": "application/json"},
        json={"model": cfg.get("deepseek_model", "deepseek-chat"),
              "messages": [{"role": "system", "content": sys_prompt},
                           {"role": "user", "content": text}],
              "temperature": 0.2,
              "max_tokens": 4000},
        timeout=60)
    r.raise_for_status()
    out = r.json()["choices"][0]["message"]["content"].strip()
    return out or text


def paste(text):
    old = ""
    try:
        old = pyperclip.paste() or ""
    except Exception:
        pass
    pyperclip.copy(text)
    time.sleep(0.08)
    try:
        keyboard.send("ctrl+v")
        time.sleep(0.1)
        return "ok"
    except Exception as e:
        log("粘贴失败: " + repr(e))
        return "clip"


# ------------------------- 状态与浮窗 -------------------------

UI = {"phase": "idle", "msg": "", "tone": "white", "until": 0.0}
BARS = 26


class Float(tk.Tk):
    def __init__(self):
        super().__init__()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)
        try:
            self.attributes("-transparentcolor", "#010203")
            bg = "#010203"
        except Exception:
            bg = "#101010"
        self.w, self.h = 220, 80
        self.canvas = tk.Canvas(self, width=self.w, height=self.h,
                                bg=bg, highlightthickness=0)
        self.canvas.pack()
        sw = self.winfo_screenwidth()
        self.geometry("%dx%d+%d+%d" % (self.w, self.h, (sw - self.w) // 2, 80))
        self.hist = [0.0] * BARS
        self.shown = False
        self.tone_colors = {
            "white": "#fafafa", "dim": "#b8b8b8",
            "green": "#4ddb8c", "warn": "#f9b74d", "red": "#fa665c",
        }

    def tick(self):
        ph = UI["phase"]
        now = time.time()
        alpha = 0.0
        label = ""
        tone = "white"
        if ph == "rec":
            target = min(1.0, rec.level / 2000.0)
            prev = self.hist[-1]
            self.hist.pop(0)
            self.hist.append(target if target > prev * 0.7 else prev * 0.7)
            label = "聆听中 · 深度整理 · 松手结束" if UI.get("deep") else "聆听中 · 轻度 · 再按一下结束"
            alpha, tone = 1.0, "white"
        elif ph == "think":
            self.hist = [0.14 + 0.22 * (0.5 + 0.5 * np.sin(now * 5.2 - i * 0.42))
                         for i in range(BARS)]
            label, tone, alpha = "整理中…", "dim", 1.0
        elif ph in ("ok", "err"):
            self.hist = [0.92 if ph == "ok" else 0.55] * BARS
            label = UI.get("msg") or ("已插入" if ph == "ok" else "出错了")
            tone = UI.get("tone") or ("green" if ph == "ok" else "red")
            alpha = 1.0
            if now >= UI["until"]:
                UI["phase"] = "idle"

        self.canvas.delete("all")
        self.canvas.create_rectangle(0, 0, self.w, self.h, fill="#101010",
                                     outline="#2a2a2a")
        col = self.tone_colors.get(tone, "#fafafa")
        pad, bw, maxh, cy = 18.0, 4.0, 30.0, self.h - 30.0
        gap = (self.w - 2 * pad - BARS * bw) / (BARS - 1)
        for i in range(BARS):
            bh = 3.0 + max(0.0, min(1.0, self.hist[i])) * maxh
            x = pad + i * (bw + gap)
            self.canvas.create_rectangle(x, cy - bh / 2, x + bw, cy + bh / 2,
                                         fill=col, outline="")
        if label:
            self.canvas.create_text(self.w / 2, self.h - 14, text=label,
                                    fill="#f7f7f7", font=("Microsoft YaHei", 10))

        cur = float(self.attributes("-alpha"))
        self.attributes("-alpha", min(alpha, cur + 0.16) if alpha > cur else max(alpha, cur - 0.16))
        if alpha > 0 and not self.shown:
            self.deiconify()
            self.shown = True
        elif alpha == 0 and self.shown:
            self.withdraw()
            self.shown = False
        self.after(33, self.tick)


float_win = Float()


# ------------------------- 主流程 -------------------------

state = {"recording": False, "busy": False, "deep": False,
         "press_t": 0.0, "timer": None, "mode": "light"}


def set_phase(phase, secs=0.0, msg="", tone=None):
    UI["phase"] = phase
    UI["msg"] = msg
    UI["tone"] = tone or "white"
    if secs:
        UI["until"] = time.time() + secs


def start_record():
    state["recording"] = True
    state["deep"] = False
    state["mode"] = "light"
    UI["deep"] = False
    rec.start()
    set_phase("rec")
    log("开始录音[light]")


def upgrade_deep():
    if state["recording"] and not state["deep"]:
        state["deep"] = True
        state["mode"] = "deep"
        UI["deep"] = True
        log("按住超过 %.1fs，升级为深度整理" % HOLD_DEEP)


def stop_record():
    audio = rec.stop()
    state["recording"] = False
    state["busy"] = True
    set_phase("think")
    threading.Thread(target=process, args=(audio, state["mode"]), daemon=True).start()


def process(audio, mode="light"):
    t0 = time.time()
    try:
        if audio is None or len(audio) < SR * 0.4:
            set_phase("err", 1.3, "太短了，没说就松开了")
            return
        if int(np.abs(audio).max()) < 100:
            set_phase("err", 1.6, "没听到声音，检查麦克风")
            return
        text = asr(wav_bytes(audio))
        if not text:
            set_phase("err", 1.5, "没听清，再说一次")
            return
        core = "".join(c for c in text if c.isalnum())
        if len(core) < 2:
            set_phase("err", 1.3, "只听到语气词，再说一次")
            return
        if mode == "deep" and len(text) < 12:
            mode = "light"
        out = polish(text, mode)
        res = paste(out)
        if res == "ok":
            set_phase("ok", 1.2, "已插入 %d 字" % len(out))
        else:
            set_phase("ok", 4.5, "已复制 · 点输入框后 Ctrl+V", tone="warn")
        log("完成 %s 总计%.2fs" % (mode, time.time() - t0))
    except Exception as e:
        log("错误 " + repr(e))
        set_phase("err", 1.8, "出错了，稍后再试")
    finally:
        state["busy"] = False


def on_press(e=None):
    if state["busy"]:
        return
    if state["recording"]:
        stop_record()          # 第二次点击：结束
        return
    state["press_t"] = time.time()
    start_record()
    t = threading.Timer(HOLD_DEEP, upgrade_deep)
    t.daemon = True
    state["timer"] = t
    t.start()


def on_release(e=None):
    if not state["recording"]:
        return
    if state["deep"]:
        state["deep"] = False
        stop_record()


def main():
    if not cfg.get("aliyun_key") or not cfg.get("deepseek_key"):
        print("请先在 config.json 里填 aliyun_key 和 deepseek_key")
        return

    keyboard.on_press_key(HOTKEY, on_press, suppress=False)
    keyboard.on_release_key(HOTKEY, on_release, suppress=False)
    log("服务启动：%s 轻按=轻度 / 按住=深度" % HOTKEY)
    print("TypePulse 已启动。%s：轻按一下开始，再轻按一下结束；按住说话松手结束。" % HOTKEY)

    float_win.after(33, float_win.tick)
    try:
        float_win.mainloop()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
