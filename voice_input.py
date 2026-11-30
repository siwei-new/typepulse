#!/usr/bin/env python3
# 语音输入：右 Option 轻整理 / 右 Command 深度整理，带声纹浮窗
import base64, fcntl, io, json, math, os, queue, re, subprocess, sys, threading, time, wave
import numpy as np
import requests
import sounddevice as sd
import Quartz
import objc
from ApplicationServices import (AXUIElementCreateSystemWide, AXUIElementCreateApplication,
                                AXUIElementCopyAttributeValue, AXUIElementSetAttributeValue,
                                kAXFocusedUIElementAttribute, kAXRoleAttribute, AXIsProcessTrusted,
                                AXUIElementSetMessagingTimeout)
from AppKit import (
    NSApplication, NSApplicationActivationPolicyAccessory, NSPanel, NSView, NSColor,
    NSBezierPath, NSFont, NSMakeRect, NSWindowStyleMaskBorderless,
    NSWindowStyleMaskNonactivatingPanel, NSBackingStoreBuffered,
    NSWindowCollectionBehaviorCanJoinAllSpaces, NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSWindowCollectionBehaviorStationary, NSStatusWindowLevel, NSScreen, NSTimer, NSObject, NSEvent,
    NSString, NSFontAttributeName, NSForegroundColorAttributeName)

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".voiceinput")
CFG_PATH = os.path.join(BASE, "config.json")
LOG_PATH = os.path.join(BASE, "voiceinput.log")
SR = 16000

try:
    cfg = json.load(open(CFG_PATH))
except Exception:
    os.makedirs(BASE, exist_ok=True)
    cfg = {}
    try:
        with open(CFG_PATH, "w") as _f:
            json.dump({"deepseek_model": "deepseek-chat", "hotkey_keycode": 54,
                       "hotkey_name": "右 Command", "sound": True}, _f, ensure_ascii=False, indent=2)
        os.chmod(CFG_PATH, 0o600)
    except Exception:
        pass

HOTKEY = int(cfg.get("hotkey_keycode", 54))
KEYMAP = {HOTKEY: "cmd"}
FLAGMAP = {54: Quartz.kCGEventFlagMaskCommand}
HOLD_DEEP = 0.5


def save_cfg():
    try:
        with open(CFG_PATH, "w") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.chmod(CFG_PATH, 0o600)
        return True
    except Exception as e:
        log("保存配置失败 " + repr(e))
        return False

# 界面状态：phase = idle / rec / think / ok / err
UI = {"phase": "idle", "until": 0.0, "shown": False, "level": 0.0, "msg": ""}
UIWIN = {}
BAR_N = 26


def log(msg):
    try:
        with open(LOG_PATH, "a") as f:
            f.write(time.strftime("%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def play(name):
    if not cfg.get("sound", True):
        return
    try:
        subprocess.Popen(["afplay", "/System/Library/Sounds/%s.aiff" % name],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def notify(msg):
    try:
        subprocess.Popen(["osascript", "-e",
                          'display notification "%s" with title "语音输入"' % msg],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def set_phase(phase, secs=0.0, msg="", tone=None):
    UI["phase"] = phase
    UI["msg"] = msg
    UI["tone"] = tone
    if secs:
        UI["until"] = time.time() + secs


# ---------------- 声纹浮窗 ----------------

class WaveView(NSView):
    def initWithFrame_(self, frame):
        self = objc.super(WaveView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.hist = [0.0] * BAR_N
        self.label = ""
        self.tone = "white"
        return self

    def drawRect_(self, rect):
        b = self.bounds()
        w, h = b.size.width, b.size.height
        p = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            NSMakeRect(0.5, 0.5, w - 1, h - 1), 18, 18)
        NSColor.colorWithCalibratedWhite_alpha_(0.06, 0.97).set()
        p.fill()
        NSColor.colorWithCalibratedWhite_alpha_(1.0, 0.13).set()
        p.setLineWidth_(1.0)
        p.stroke()

        tone = self.tone
        if tone == "green":
            col = NSColor.colorWithCalibratedRed_green_blue_alpha_(0.30, 0.86, 0.55, 1.0)
        elif tone == "warn":
            col = NSColor.colorWithCalibratedRed_green_blue_alpha_(0.98, 0.72, 0.30, 1.0)
        elif tone == "red":
            col = NSColor.colorWithCalibratedRed_green_blue_alpha_(0.98, 0.40, 0.36, 1.0)
        elif tone == "dim":
            col = NSColor.colorWithCalibratedWhite_alpha_(0.72, 0.8)
        else:
            col = NSColor.colorWithCalibratedWhite_alpha_(0.98, 1.0)
        col.set()

        n = BAR_N
        pad, bw, maxh, cy = 18.0, 4.0, 30.0, h - 30.0
        gap = (w - 2 * pad - n * bw) / (n - 1)
        for i in range(n):
            val = self.hist[i] if i < len(self.hist) else 0.0
            bh = 3.0 + max(0.0, min(1.0, val)) * maxh
            bar = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                NSMakeRect(pad + i * (bw + gap), cy - bh / 2.0, bw, bh), 2, 2)
            bar.fill()

        if self.label:
            attrs = {NSFontAttributeName: NSFont.systemFontOfSize_(12.0),
                     NSForegroundColorAttributeName: NSColor.colorWithCalibratedWhite_alpha_(0.97, 1.0)}
            s = NSString.stringWithString_(self.label)
            size = s.sizeWithAttributes_(attrs)
            s.drawAtPoint_withAttributes_(((w - size.width) / 2.0, 12.0), attrs)


class Panel(NSPanel):
    def canBecomeKeyWindow(self):
        return False

    def canBecomeMainWindow(self):
        return False


class Ticker(NSObject):
    def initWithView_(self, view):
        self = objc.super(Ticker, self).init()
        if self is None:
            return None
        self.view = view
        return self

    def tick_(self, timer):
        try:
            ph = UI["phase"]
            v = self.view
            win = UIWIN["w"]
            now = time.time()
            alpha = 0.0
            if ph == "rec":
                target = min(1.0, UI.get("level", 0.0) / 2000.0)
                prev = v.hist[-1]
                v.hist.pop(0)
                v.hist.append(target if target > prev * 0.7 else prev * 0.7)
                if state.get("mode") == "deep":
                    v.label = "聆听中 · 深度整理 · 松手结束"
                else:
                    v.label = "聆听中 · 轻度 · 再按一下结束"
                v.tone = "white"
                alpha = 1.0
            elif ph == "think":
                v.hist = [0.14 + 0.22 * (0.5 + 0.5 * math.sin(now * 5.2 - i * 0.42))
                          for i in range(BAR_N)]
                v.label = "整理中…"
                v.tone = "dim"
                alpha = 1.0
            elif ph == "ok":
                v.hist = [0.92] * BAR_N
                v.label = UI.get("msg") or "已插入"
                v.tone = UI.get("tone") or "green"
                alpha = 1.0
                if now >= UI["until"]:
                    UI["phase"] = "idle"
            elif ph == "err":
                v.hist = [0.55] * BAR_N
                v.label = UI.get("msg") or "没听清，再试一次"
                v.tone = "red"
                alpha = 1.0
                if now >= UI["until"]:
                    UI["phase"] = "idle"

            if UI.get("place"):
                place_window(win)
                UI["place"] = False
            if alpha > 0 and not UI["shown"]:
                win.orderFrontRegardless()
                UI["shown"] = True
            cur = win.alphaValue()
            step = 0.22 if alpha > cur else 0.16
            if alpha > cur:
                cur = min(alpha, cur + step)
            elif alpha < cur:
                cur = max(alpha, cur - step)
            win.setAlphaValue_(cur)
            v.setNeedsDisplay_(True)
        except Exception as e:
            log("界面错误 " + repr(e))


def place_window(win):
    try:
        vf = NSScreen.mainScreen().visibleFrame()
        m = NSEvent.mouseLocation()
        w = win.frame().size.width
        h = win.frame().size.height
        x = m.x - w / 2.0
        y = m.y - h - 26.0
        if y < vf.origin.y + 8:
            y = m.y + 26.0
        if y + h > vf.origin.y + vf.size.height - 8:
            y = vf.origin.y + vf.size.height - h - 8
        if y < vf.origin.y + 8:
            y = vf.origin.y + 8
        x = max(vf.origin.x + 8, min(x, vf.origin.x + vf.size.width - w - 8))
        win.setFrameOrigin_((x, y))
    except Exception as e:
        log("定位错误 " + repr(e))


def build_ui():
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    vf = NSScreen.mainScreen().visibleFrame()
    w, h = 220.0, 80.0
    x = vf.origin.x + (vf.size.width - w) / 2.0
    y = vf.origin.y + 30.0
    win = Panel.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(x, y, w, h),
        NSWindowStyleMaskBorderless | NSWindowStyleMaskNonactivatingPanel,
        NSBackingStoreBuffered, False)
    win.setLevel_(NSStatusWindowLevel)
    win.setOpaque_(False)
    win.setBackgroundColor_(NSColor.clearColor())
    win.setHasShadow_(False)
    win.setIgnoresMouseEvents_(True)
    win.setReleasedWhenClosed_(False)
    win.setAlphaValue_(0.0)
    win.setCollectionBehavior_(
        NSWindowCollectionBehaviorCanJoinAllSpaces |
        NSWindowCollectionBehaviorFullScreenAuxiliary |
        NSWindowCollectionBehaviorStationary)
    view = WaveView.alloc().initWithFrame_(NSMakeRect(0, 0, w, h))
    win.setContentView_(view)
    UIWIN["w"] = win
    ticker = Ticker.alloc().initWithView_(view)
    NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
        1.0 / 30.0, ticker, "tick:", None, True)
    UIWIN["ticker"] = ticker
    return app, win, view


# ---------------- 录音 ----------------

class Recorder:
    def __init__(self):
        self.buf = []
        self.stream = None
        self.active = False
        self.t0 = 0.0
        self.guard = None

    def start(self):
        self.buf = []
        self.active = True
        self.t0 = time.time()
        UI["level"] = 0.0

        def cb(indata, frames, t, status):
            if self.active:
                self.buf.append(indata.copy())
                try:
                    UI["level"] = float(np.sqrt(np.mean(indata.astype(np.float32) ** 2)))
                except Exception:
                    pass

        self.stream = sd.InputStream(samplerate=SR, channels=1, dtype="int16",
                                     callback=cb, blocksize=1024)
        self.stream.start()
        self.guard = threading.Timer(180, self._auto_stop)
        self.guard.daemon = True
        self.guard.start()

    def _auto_stop(self):
        if self.active:
            stop_record()

    def stop(self):
        self.active = False
        if self.guard:
            self.guard.cancel()
        try:
            if self.stream:
                self.stream.stop()
                self.stream.close()
        except Exception:
            pass
        self.stream = None
        if not self.buf:
            return None
        return np.concatenate(self.buf, axis=0).reshape(-1)


rec = Recorder()
state = {"recording": False, "clicks": 0, "press_t": 0.0, "busy": False}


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
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation",
        headers={"Authorization": "Bearer " + cfg["aliyun_key"],
                 "Content-Type": "application/json"},
        json={"model": "qwen3-asr-flash",
              "input": {"messages": [{"role": "user", "content": [
                  {"type": "audio", "audio": "data:audio/wav;base64," + base64.b64encode(wb).decode()}]}]}},
        timeout=60)
    if r.status_code != 200:
        log("识别接口返回 %d: %s" % (r.status_code, r.text[:200]))
        r.raise_for_status()
    d = r.json()
    try:
        return d["output"]["choices"][0]["message"]["content"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        log("识别无有效结果: " + json.dumps(d, ensure_ascii=False)[:300])
        return ""


SYS_LIGHT = ("你是转写校对器，不是编辑。只允许做四件事：删除语气词（嗯、啊、那个、就是说、然后呢）、"
             "删除重复的词句、删除说到一半又改口的那半句、补全标点和修正错别字。"
             "除此之外，原文每一个词都必须原样保留：不许换同义词、不许合并或拆分句子、"
             "不许调整语序、不许改句式、不许增加任何内容。直接输出校对后的文本。")

SYS_DEEP = ("下面是某人的一段口头表达，可能啰嗦、反复改口、逻辑跳跃。请把它重写成清晰、有条理的书面表达："
            "合并重复的说法，删掉自我修正和无意义的口头语，按逻辑顺序重新组织，必要时分点。"
            "只能使用原文已有的信息，不得添加任何事实、数据或观点，不得解释或点评。直接输出正文。")


def polish(text, mode="light"):
    r = requests.post("https://api.deepseek.com/v1/chat/completions",
                      headers={"Authorization": "Bearer " + cfg["deepseek_key"],
                               "Content-Type": "application/json"},
                      json={"model": cfg.get("deepseek_model", "deepseek-flash"),
                            "messages": [{"role": "system", "content": SYS_DEEP if mode == "deep" else SYS_LIGHT},
                                         {"role": "user", "content": text}],
                            "temperature": 0.2, "max_tokens": 4000},
                      timeout=60)
    r.raise_for_status()
    d = r.json()
    ch = d["choices"][0]
    out = (ch.get("message", {}).get("content") or "").strip()
    if not out:
        log("整理返回空 finish=%s usage=%s，回退原文" % (ch.get("finish_reason"), d.get("usage")))
        return text
    return out


TEXT_ROLES = ("AXTextField", "AXTextArea", "AXComboBox", "AXSearchField", "AXSecureTextField")


def focused_el():
    """取当前有焦点的元素。
    先问前台 App 自己（豆包、Chrome 这类 Electron/Chromium 应用也能答），
    系统级接口对它们常常直接报错，所以放在后面兜底。"""
    try:
        from AppKit import NSWorkspace
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        pid = app.processIdentifier() if app else 0
        if pid and pid != os.getpid():
            root = AXUIElementCreateApplication(pid)
            AXUIElementSetMessagingTimeout(root, 0.8)
            err, el = AXUIElementCopyAttributeValue(root, kAXFocusedUIElementAttribute, None)
            if err == 0 and el is not None:
                return el
    except Exception:
        pass
    try:
        sysw = AXUIElementCreateSystemWide()
        AXUIElementSetMessagingTimeout(sysw, 1.0)
        err, el = AXUIElementCopyAttributeValue(sysw, kAXFocusedUIElementAttribute, None)
        if err or el is None:
            return None
        return el
    except Exception:
        return None


def el_role(el):
    if el is None:
        return None
    try:
        e, r = AXUIElementCopyAttributeValue(el, kAXRoleAttribute, None)
        if e == 0 and r:
            return str(r)
    except Exception:
        pass
    return None


def ax_text(el):
    if el is None:
        return None
    try:
        e, v = AXUIElementCopyAttributeValue(el, "AXValue", None)
        if e == 0 and v is not None:
            return str(v)
    except Exception:
        pass
    return None


def front_is_desktop():
    """前台是不是访达/桌面——只有这种才算"真的没地方接字" """
    try:
        from AppKit import NSWorkspace
        a = NSWorkspace.sharedWorkspace().frontmostApplication()
        bid = a.bundleIdentifier() or ""
        name = a.localizedName() or ""
        return bid == "com.apple.finder" or name in ("访达", "Finder")
    except Exception:
        return False


def focus_info():
    """返回 (True/False/None, 角色名或错误信息)"""
    try:
        el = focused_el()
        if el is None:
            return None, "no-focus"
        r = el_role(el)
        if not r:
            return None, "no-role"
        return (r in TEXT_ROLES), r
    except Exception as ex:
        return None, repr(ex)[:60]


def text_focus_state():
    return focus_info()[0]


def paste(text):
    """往光标处送字。返回：
    ok   = 确认已经插进去了（绿色）
    clip = 没找到输入框，或插了但验证不了（橙色，文字在剪贴板里）"""
    el = focused_el()
    role = el_role(el)
    st = bool(role and role in TEXT_ROLES)
    log("粘贴前焦点=%r role=%s 前台桌面=%s" % (st, role, front_is_desktop()))

    if front_is_desktop() or not st:
        subprocess.run(["pbcopy"], input=text.encode("utf-8"))
        log("没有可落字的输入框，文字留在剪贴板")
        return "clip"

    old = subprocess.run(["pbpaste"], capture_output=True).stdout
    before = ax_text(el)
    subprocess.run(["pbcopy"], input=text.encode("utf-8"))
    time.sleep(0.05)
    subprocess.run(["osascript", "-e",
                    'tell application "System Events" to keystroke "v" using command down'],
                   capture_output=True)
    time.sleep(0.3)

    # 回读校验：只看焦点元素里有没有刚送进去的那段字
    probe = text.strip()[:10]
    ok = False
    for _ in range(4):
        after = ax_text(el)
        if after is None:
            el = focused_el()
            after = ax_text(el)
        if after:
            if probe and probe in after:
                ok = True
                break
            if not probe and before is not None and after != before:
                ok = True
                break
        time.sleep(0.12)

    if ok:
        subprocess.run(["pbcopy"], input=old)
        return "ok"

    log("粘贴后没读到变化，文字留在剪贴板给用户手动粘贴")
    return "clip"


def process(audio, mode="light"):
    try:
        if audio is None or len(audio) < SR * 0.4:
            play("Basso")
            set_phase("err", 1.3, "太短了，没说就松开了")
            log("录音太短，丢弃")
            return
        peak = int(np.abs(audio).max())
        if peak < 100:
            notify("没听到声音，检查一下麦克风")
            play("Basso")
            set_phase("err", 1.6, "没听到声音，检查麦克风")
            log("录音几乎无声 peak=%d" % peak)
            return
        if peak < 3000:
            gain = min(12.0, 9000.0 / peak)
            audio = np.clip(audio.astype(np.float32) * gain, -32768, 32767).astype(np.int16)
            log("增益 %.1fx (peak=%d)" % (gain, peak))
        play("Pop")
        set_phase("think")
        t0 = time.time()
        raw = asr(wav_bytes(audio))
        t1 = time.time()
        log("识别 %.2fs: %s" % (t1 - t0, raw[:100]))
        if not raw:
            notify("没听清，再说一次")
            play("Basso")
            set_phase("err", 1.6, "没听清，再说一次")
            return
        core = re.sub(r"[\s，。、？！,.?!…~～\-—：;；\"'“”‘’]", "", raw)
        core = re.sub(r"^(嗯|啊|呃|哦|唔|诶|额)+", "", core)
        if len(core) < 2:
            log("识别结果无实质内容: %r" % raw)
            play("Basso")
            set_phase("err", 1.6, "只听到语气词，再说一次")
            return
        use_mode = mode
        if mode == "deep" and len(core) < 12:
            use_mode = "light"
            log("文本仅 %d 字，深度降级为轻度" % len(core))
        out = polish(raw, use_mode) or raw
        t2 = time.time()
        log("整理[%s] %.2fs: %s" % (use_mode, t2 - t1, out[:100]))
        res = paste(out)
        play("Glass")
        if res == "clip":
            set_phase("ok", 4.5, "已复制 · 点输入框按 ⌘V 粘贴", tone="warn")
        else:
            set_phase("ok", 1.2, "已插入 %d 字" % len(out))
        log("完成 总计%.2fs" % (t2 - t0))
    except Exception as e:
        log("错误 " + repr(e))
        notify("出错了，稍后再试")
        play("Basso")
        set_phase("err", 1.8, "出错了，稍后再试")
    finally:
        state["busy"] = False


def start_record():
    rec.start()
    state["recording"] = True
    state["clicks"] = 0
    UI["shown"] = False
    UI["place"] = True
    set_phase("rec")
    play("Tink")
    log("开始录音[%s]" % state.get("mode", "light"))


def stop_record():
    audio = rec.stop()
    state["recording"] = False
    state["busy"] = True
    log("停止录音 时长%.1fs" % (time.time() - rec.t0))
    set_phase("think")
    threading.Thread(target=process, args=(audio, state.get("mode", "light")), daemon=True).start()


def upgrade_to_deep():
    try:
        if state["recording"] and state.get("can_upgrade") and not state["busy"]:
            state["mode"] = "deep"
            state["deep_hold"] = True
            log("按住超过 %.1fs，本次升级为深度整理" % HOLD_DEEP)
    except Exception as e:
        log("升级错误 " + repr(e))


def on_press(ts):
    if state["busy"]:
        return
    state["press_t"] = ts
    if state["recording"]:
        return
    state["mode"] = "light"
    state["can_upgrade"] = True
    state["deep_hold"] = False
    start_record()
    t = threading.Timer(HOLD_DEEP, upgrade_to_deep)
    t.daemon = True
    t.start()
    state["up_timer"] = t


def on_release(ts):
    state["can_upgrade"] = False
    t = state.get("up_timer")
    if t:
        t.cancel()
    if state["busy"] or not state["recording"]:
        return
    held = ts - state["press_t"]
    if state["deep_hold"]:
        state["deep_hold"] = False
        stop_record()
        return
    if held >= 0.8:
        stop_record()
    else:
        state["clicks"] += 1
        if state["clicks"] >= 2:
            stop_record()


events = queue.Queue()


def worker():
    while True:
        action, ts, mode = events.get()
        try:
            if action == "press":
                on_press(ts)
            else:
                on_release(ts)
        except Exception as e:
            log("处理错误 " + repr(e))


tap_holder = {}


def cb(proxy, type_, event, refcon):
    try:
        if type_ == Quartz.kCGEventTapDisabledByTimeout:
            Quartz.CGEventTapEnable(tap_holder["tap"], True)
            return event
        if type_ == Quartz.kCGEventFlagsChanged:
            kc = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
            if kc in KEYMAP:
                flags = Quartz.CGEventGetFlags(event)
                down = bool(flags & FLAGMAP[kc])
                events.put(("press" if down else "release", time.time(), KEYMAP[kc]))
    except Exception as e:
        log("回调错误 " + repr(e))
    return event


def request_permissions():
    """让系统自己弹授权框，并把 App 登记进授权列表。
    比让用户手动去列表里拖 App 可靠得多。"""
    try:
        Quartz.CGRequestListenEventAccess()   # 输入监控
    except Exception as e:
        log("请求输入监控失败 " + repr(e))
    try:
        Quartz.CGRequestPostEventAccess()     # 辅助功能
    except Exception as e:
        log("请求辅助功能失败 " + repr(e))
    try:
        from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
        AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
    except Exception as e:
        log("请求辅助功能弹窗失败 " + repr(e))


PRIVACY_URL = "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"


def open_privacy_pane():
    try:
        subprocess.Popen(["open", PRIVACY_URL])
        return True
    except Exception as e:
        log("打开权限设置失败 " + repr(e))
        return False


def perm_ok():
    try:
        return bool(AXIsProcessTrusted())
    except Exception:
        return True


MON = {"token": None}


def install_monitor():
    """全局按键监听。用 NSEvent 而不是 CGEventTap，
    这样只需要"辅助功能"一个权限，不用碰"输入监控"。"""
    try:
        from AppKit import NSEventMaskFlagsChanged, NSEventModifierFlagCommand
        if MON["token"]:
            try:
                NSEvent.removeMonitor_(MON["token"])
            except Exception:
                pass
            MON["token"] = None

        def handler(ev):
            try:
                if ev.keyCode() == HOTKEY:
                    down = bool(ev.modifierFlags() & NSEventModifierFlagCommand)
                    events.put(("press" if down else "release", time.time(), KEYMAP[HOTKEY]))
            except Exception as e:
                log("监听回调错误 " + repr(e))

        MON["token"] = NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
            NSEventMaskFlagsChanged, handler)
        log("按键监听已挂上(NSEvent)")
    except Exception as e:
        log("挂监听失败 " + repr(e))


def set_perm_item(ok):
    """菜单里的权限状态行，点一下就能跳到系统设置。"""
    item = STATUS.get("perm_item")
    if item is not None:
        try:
            if ok:
                item.setTitle_("辅助功能权限：已授权 ✓")
                item.setEnabled_(False)
            else:
                item.setTitle_("辅助功能权限：未授权，点这里去开 →")
                item.setEnabled_(True)
        except Exception:
            pass


def perm_watch():
    """每 2 秒看一次授权状态：没授权就弹系统框 + 提示，授权了就立刻可用。"""
    from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
    from PyObjCTools import AppHelper
    last = None
    asked = False
    while True:
        try:
            ok = bool(AXIsProcessTrusted())
        except Exception:
            ok = True
        if ok != last:
            last = ok
            AppHelper.callAfter(lambda v=ok: set_perm_item(v))
            if ok:
                log("辅助功能授权=True，监听就绪")
                set_status("已就绪")
                AppHelper.callAfter(install_monitor)
                set_phase("ok", 2.0, "已就绪，可以说话了")
            else:
                log("辅助功能授权=False，需要用户授权")
                set_status("需要授权")
                set_phase("err", 3600, "需要授权：系统设置 → 隐私 → 辅助功能")
                if not asked:
                    asked = True
                    try:
                        AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
                    except Exception as e:
                        log("请求辅助功能失败 " + repr(e))
                    open_privacy_pane()
        time.sleep(2)


STATUS = {"item": None, "state": None, "perm_item": None, "handler": None}


def set_status(text):
    try:
        if STATUS.get("state") is not None:
            STATUS["state"].setTitle_("状态：" + text)
    except Exception:
        pass


class MenuHandler(NSObject):
    def openSettings_(self, sender):
        try:
            from PyObjCTools import AppHelper
            AppHelper.callAfter(lambda: setup_config_dialog(False))
        except Exception as e:
            log("打开设置失败 " + repr(e))

    def openAccessibility_(self, sender):
        open_privacy_pane()

    def openPermWindow_(self, sender):
        show_perm_window()

    def toggleSound_(self, sender):
        cfg["sound"] = bool(sender.state())
        save_cfg()
        log("提示音=%s" % cfg["sound"])

    def openLog_(self, sender):
        subprocess.Popen(["open", LOG_PATH])

    def openFolder_(self, sender):
        subprocess.Popen(["open", BASE])

    def quitApp_(self, sender):
        NSApplication.sharedApplication().terminate_(None)


def build_status_item():
    """菜单栏常驻图标：随时能改 Key、看状态、退出。"""
    try:
        from AppKit import NSStatusBar, NSVariableStatusItemLength, NSMenu, NSMenuItem, NSImage
        bar = NSStatusBar.systemStatusBar()
        item = bar.statusItemWithLength_(NSVariableStatusItemLength)
        img = None
        try:
            img = NSImage.imageWithSystemSymbolName_accessibilityDescription_("waveform", "TypePulse")
        except Exception:
            img = None
        if img is not None:
            img.setTemplate_(True)
            img.setSize_((17.0, 17.0))
            item.button().setImage_(img)
        else:
            item.button().setTitle_("TP")
        try:
            item.button().setToolTip_("TypePulse · 按右 Command 说话")
        except Exception:
            pass

        h = MenuHandler.alloc().init()
        menu = NSMenu.alloc().init()

        st = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("状态：启动中…", "", "")
        st.setEnabled_(False)
        menu.addItem_(st)

        pm = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "辅助功能权限：已授权 ✓" if perm_ok() else "辅助功能权限：未授权，点这里去开 →",
            "openAccessibility:", "")
        pm.setTarget_(h)
        pm.setEnabled_(False if perm_ok() else True)
        menu.addItem_(pm)

        menu.addItem_(NSMenuItem.separatorItem())

        i0 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("权限设置…", "openPermWindow:", "")
        i0.setTarget_(h)
        menu.addItem_(i0)

        i1 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("设置模型 API…", "openSettings:", ",")
        i1.setTarget_(h)
        menu.addItem_(i1)

        i2 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("提示音", "toggleSound:", "")
        i2.setTarget_(h)
        i2.setState_(1 if cfg.get("sound", True) else 0)
        menu.addItem_(i2)

        menu.addItem_(NSMenuItem.separatorItem())

        i3 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("打开运行日志", "openLog:", "")
        i3.setTarget_(h)
        menu.addItem_(i3)

        i4 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("打开数据文件夹", "openFolder:", "")
        i4.setTarget_(h)
        menu.addItem_(i4)

        menu.addItem_(NSMenuItem.separatorItem())
        i5 = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_("退出 TypePulse", "quitApp:", "q")
        i5.setTarget_(h)
        menu.addItem_(i5)

        item.setMenu_(menu)
        STATUS["item"] = item
        STATUS["state"] = st
        STATUS["perm_item"] = pm
        STATUS["handler"] = h
        log("菜单栏图标已就绪")
    except Exception as e:
        log("菜单栏创建失败 " + repr(e))


PERMWIN = {"panel": None, "title": None, "status": None, "btn": None, "handler": None, "timer": None}


class PermWinHandler(NSObject):
    def openPerm_(self, sender):
        open_privacy_pane()

    def closeWin_(self, sender):
        try:
            PERMWIN["panel"].orderOut_(None)
        except Exception:
            pass

    def refresh_(self, timer):
        update_perm_window()


def update_perm_window():
    try:
        ok = perm_ok()
        if PERMWIN.get("title") is not None:
            PERMWIN["title"].setStringValue_("权限已齐全" if ok else "还差 1 项权限")
        if PERMWIN.get("status") is not None:
            if ok:
                PERMWIN["status"].setStringValue_("已授权 ✓")
                PERMWIN["status"].setTextColor_(NSColor.systemGreenColor())
            else:
                PERMWIN["status"].setStringValue_("未授权")
                PERMWIN["status"].setTextColor_(NSColor.systemOrangeColor())
        if PERMWIN.get("btn") is not None:
            PERMWIN["btn"].setHidden_(bool(ok))
    except Exception as e:
        log("刷新权限窗口失败 " + repr(e))


def build_perm_window():
    from AppKit import (NSPanel, NSWindowStyleMaskTitled, NSWindowStyleMaskClosable,
                        NSBackingStoreBuffered, NSMakeRect, NSTextField, NSFont, NSColor,
                        NSButton, NSBezelStyleRounded, NSTimer, NSApplication)
    panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, 380, 200),
        NSWindowStyleMaskTitled | NSWindowStyleMaskClosable,
        NSBackingStoreBuffered, False)
    panel.setTitle_("TypePulse 权限")
    panel.setReleasedWhenClosed_(False)
    panel.center()
    cv = panel.contentView()

    def label(x, y, w, h, text, size=12, bold=False, gray=False):
        f = NSTextField.alloc().initWithFrame_(NSMakeRect(x, y, w, h))
        f.setStringValue_(text)
        f.setBezeled_(False)
        f.setDrawsBackground_(False)
        f.setEditable_(False)
        f.setSelectable_(False)
        f.setFont_(NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size))
        if gray:
            f.setTextColor_(NSColor.secondaryLabelColor())
        cv.addSubview_(f)
        return f

    t = label(20, 158, 240, 22, "还差 1 项权限", 16, True)
    label(20, 138, 340, 16, "只这一项。开了就能在任何输入框里说话。", 11, gray=True)
    label(20, 106, 160, 18, "辅助功能", 13, True)
    label(20, 88, 300, 16, "读取光标位置，把文字送进输入框", 11, gray=True)

    st = label(250, 106, 110, 18, "未授权", 12)
    st.setAlignment_(2)  # 右对齐

    h = PermWinHandler.alloc().init()
    btn = NSButton.alloc().initWithFrame_(NSMakeRect(250, 44, 110, 30))
    btn.setTitle_("去开启…")
    btn.setBezelStyle_(NSBezelStyleRounded)
    btn.setTarget_(h)
    btn.setAction_("openPerm:")
    cv.addSubview_(btn)

    label(20, 16, 340, 16, "开启后 2 秒内自动生效，不用重启。", 10, gray=True)

    PERMWIN.update({"panel": panel, "title": t, "status": st, "btn": btn, "handler": h})
    PERMWIN["timer"] = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
        1.0, h, "refresh:", None, True)


def show_perm_window():
    from AppKit import NSApplication
    try:
        if PERMWIN.get("panel") is None:
            build_perm_window()
        update_perm_window()
        PERMWIN["panel"].makeKeyAndOrderFront_(None)
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        log("权限窗口已打开")
    except Exception as e:
        log("打开权限窗口失败 " + repr(e))


def setup_config_dialog(first_time=None):
    """设置面板：两个 Key + 整理模型 + 提示音，全部可视化。"""
    if first_time is None:
        first_time = not (cfg.get("aliyun_key") and cfg.get("deepseek_key"))
    try:
        from AppKit import (NSAlert, NSTextField, NSView, NSMakeRect, NSApplication,
                            NSPopUpButton, NSButton, NSTextField as TF, NSFont,
                            NSButtonTypeSwitch)
        app = NSApplication.sharedApplication()
        app.activateIgnoringOtherApps_(True)

        alert = NSAlert.alloc().init()
        ok_perm = perm_ok()
        perm_line = ("辅助功能权限：已授权 ✓" if ok_perm
                     else "辅助功能权限：未授权 ⚠️  不开启就插不进任何输入框")
        alert.setMessageText_("TypePulse 首次设置" if first_time else "TypePulse 设置")
        if first_time:
            alert.setInformativeText_(
                "填入两个 API Key 就能用了，只保存在这台电脑上。\n\n"
                "① 阿里云百炼（语音识别）\n"
                "    bailian.console.aliyun.com → 右上角 API-KEY\n"
                "② DeepSeek（文字整理）\n"
                "    platform.deepseek.com/api_keys\n\n" + perm_line)
        else:
            alert.setInformativeText_("改完保存立即生效，不用重启。\n\n" + perm_line)
        alert.addButtonWithTitle_("保存并开始" if first_time else "保存")
        if not ok_perm:
            alert.addButtonWithTitle_("打开权限设置")
        alert.addButtonWithTitle_("稍后再说" if first_time else "取消")

        box = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, 440, 152))

        f1 = NSTextField.alloc().initWithFrame_(NSMakeRect(0, 122, 440, 26))
        f1.setPlaceholderString_("粘贴阿里云百炼 API Key")
        f1.setStringValue_(cfg.get("aliyun_key", ""))
        box.addSubview_(f1)

        f2 = NSTextField.alloc().initWithFrame_(NSMakeRect(0, 90, 440, 26))
        f2.setPlaceholderString_("粘贴 DeepSeek API Key")
        f2.setStringValue_(cfg.get("deepseek_key", ""))
        box.addSubview_(f2)

        lab = TF.alloc().initWithFrame_(NSMakeRect(0, 60, 78, 20))
        lab.setStringValue_("整理模型")
        lab.setBezeled_(False)
        lab.setDrawsBackground_(False)
        lab.setEditable_(False)
        lab.setSelectable_(False)
        lab.setFont_(NSFont.systemFontOfSize_(12))
        box.addSubview_(lab)

        pop = NSPopUpButton.alloc().initWithFrame_pullsDown_(NSMakeRect(80, 55, 260, 28), False)
        pop.addItemsWithTitles_(["deepseek-chat（快，推荐）", "deepseek-reasoner（更慢更细）"])
        cur = cfg.get("deepseek_model", "deepseek-chat")
        pop.selectItemWithTitle_("deepseek-reasoner（更慢更细）" if cur == "deepseek-reasoner"
                                 else "deepseek-chat（快，推荐）")
        box.addSubview_(pop)

        chk = NSButton.alloc().initWithFrame_(NSMakeRect(0, 30, 440, 20))
        chk.setButtonType_(NSButtonTypeSwitch)
        chk.setTitle_("开始和结束时播放提示音")
        chk.setState_(1 if cfg.get("sound", True) else 0)
        chk.setFont_(NSFont.systemFontOfSize_(12))
        box.addSubview_(chk)

        tip = TF.alloc().initWithFrame_(NSMakeRect(0, 6, 440, 18))
        tip.setStringValue_("快捷键：右 Command 点一下 = 轻度，按住说话 = 深度")
        tip.setBezeled_(False)
        tip.setDrawsBackground_(False)
        tip.setEditable_(False)
        tip.setSelectable_(False)
        tip.setFont_(NSFont.systemFontOfSize_(11))
        box.addSubview_(tip)

        alert.setAccessoryView_(box)

        resp = alert.runModal()
        save_mask = 1000 if ok_perm else 1001
        if resp in (1000, save_mask):
            cfg["aliyun_key"] = f1.stringValue().strip()
            cfg["deepseek_key"] = f2.stringValue().strip()
            sel = pop.titleOfSelectedItem() or ""
            cfg["deepseek_model"] = "deepseek-reasoner" if "reasoner" in sel else "deepseek-chat"
            cfg["sound"] = bool(chk.state())
            save_cfg()
            log("设置已保存 model=%s sound=%s" % (cfg["deepseek_model"], cfg["sound"]))
            if cfg.get("sound", True):
                play("Glass")
            if not ok_perm:
                log("引导用户去开辅助功能权限")
                open_privacy_pane()
            return True
    except Exception as e:
        log("配置面板失败 " + repr(e))
    return False


def main():
    lockf = open(os.path.join(BASE, "run.lock"), "w")
    try:
        fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        print("已有实例在运行")
        return
    build_ui()
    build_status_item()
    if not cfg.get("aliyun_key") or not cfg.get("deepseek_key"):
        setup_config_dialog(True)
    install_monitor()
    threading.Thread(target=perm_watch, daemon=True).start()
    threading.Thread(target=worker, daemon=True).start()
    log("服务启动：右Command 点一下=轻度，按住=深度，声纹浮窗已就绪")
    log("辅助功能授权=%s 当前焦点=%r" % (AXIsProcessTrusted(), focus_info()))
    NSApplication.sharedApplication().run()


if __name__ == "__main__":
    main()
