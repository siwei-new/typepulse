"""TypePulse 固定外壳启动器。

App 本体只包含依赖库，业务代码从 ~/.voiceinput/voice_input.py 外部加载。
更新业务代码不需要重打包 App，签名和系统授权都保持不变。
"""
import os
import sys

EXT = os.path.expanduser("~/.voiceinput/voice_input.py")


def run():
    ext_dir = os.path.dirname(EXT)
    if ext_dir not in sys.path:
        sys.path.insert(0, ext_dir)
    import importlib.util

    spec = importlib.util.spec_from_file_location("tp_voice_input", EXT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["tp_voice_input"] = mod
    spec.loader.exec_module(mod)
    mod.main()


if __name__ == "__main__":
    run()
