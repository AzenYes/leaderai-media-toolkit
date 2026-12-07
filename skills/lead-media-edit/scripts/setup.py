# -*- coding: utf-8 -*-
"""预下载：把口播剪辑要用的大字体和音效包一次准备好，放在 ~/.claude/skill-data/lead-media-edit/。
都在用户目录下：升级 skill、插件换版本目录、重装或同时装了几份 skill 都共用，不重复下载。

python setup.py                 前台准备：先把旧版放在 skill 目录里的字体、音效包挪过来，
                                再下载缺的默认字体（约 40MB）和音效包（约 28MB，已有旧版时只下载变动的文件）。
python setup.py --background    已全部就绪时立即退出；否则起一个后台进程去下载，立即返回，不阻塞任何步骤。
                                工具包安装或更新后由插件的 SessionStart hook 调用；开工检查也调用它。
python setup.py --check         只检查，输出 JSON（fonts_ready / sfx_ready / 正在后台准备）。
--quiet                         没有新动作时什么都不输出（hook 用，避免往会话里塞文字）。

日志：~/.claude/skill-data/lead-media-edit/.setup.log
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_fonts  # noqa: E402
import sfx_pack  # noqa: E402

DATA_HOME = sfx_pack.DATA_HOME
LOCK = os.path.join(DATA_HOME, ".setup.lock")
LOG = os.path.join(DATA_HOME, ".setup.log")


def say(quiet, *a):
    if not quiet:
        print(*a, flush=True)


def fonts_ready():
    return fetch_fonts.check(fetch_fonts.manifest())["default_ready"]


def running():
    try:
        info = json.load(open(LOCK, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if time.time() - info.get("started", 0) < 3600 and sfx_pack.pid_alive(int(info.get("pid", 0))):
        return info
    try:
        os.remove(LOCK)
    except OSError:
        pass
    return None


def migrate():
    """旧版放在 skill 目录里的字体、音效包、个人偏好挪到 skill-data（本地移动，很快）。"""
    sfx_pack.migrate_legacy_pack()
    sfx_pack.migrate_legacy_prefs()
    fetch_fonts.migrate_legacy()


def prepare():
    """前台准备，返回 0 表示字体和音效包都就绪。"""
    os.makedirs(DATA_HOME, exist_ok=True)
    with open(LOCK, "w", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "started": time.time()}, f)
    try:
        ok = True
        if fonts_ready():
            print(f"字体已就绪：{fetch_fonts.FONT_DIR}", flush=True)
        else:
            m = fetch_fonts.manifest()
            ok = fetch_fonts.fetch([e for e in m["fonts"] if e["default"]]) and ok
        if sfx_pack.pack_ready():
            print(f"音效包已就绪：{sfx_pack.PACK_DIR}", flush=True)
        else:
            ok = sfx_pack.install_locked() == 0 and ok
        print("全部就绪。" if ok else "有内容没准备好，见上方日志；用到时脚本会再自动补下载。", flush=True)
        return 0 if ok else 1
    finally:
        try:
            if json.load(open(LOCK, encoding="utf-8")).get("pid") == os.getpid():
                os.remove(LOCK)
        except (OSError, ValueError):
            pass


def spawn():
    """起一个脱离当前终端的子进程执行 prepare()，立即返回 pid。"""
    os.makedirs(DATA_HOME, exist_ok=True)
    cmd = [sys.executable, os.path.abspath(__file__)]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    logf = open(LOG, "w", encoding="utf-8")
    logf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 后台预下载开始\n")
    logf.flush()
    kw = dict(stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT, env=env, close_fds=True)
    if os.name == "nt":
        base = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:  # 尽量脱离宿主的作业对象，宿主命令结束时不被一起结束
            p = subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw)  # CREATE_BREAKAWAY_FROM_JOB
        except OSError:
            p = subprocess.Popen(cmd, creationflags=base, **kw)
    else:
        p = subprocess.Popen(cmd, start_new_session=True, **kw)
    logf.close()
    with open(LOCK, "w", encoding="utf-8") as f:  # 子进程也会写；先写一份，避免紧接着再起一个
        json.dump({"pid": p.pid, "started": time.time()}, f)
    return p.pid


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--background", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    if a.check:
        print(json.dumps({"fonts_ready": fonts_ready(), "sfx_ready": sfx_pack.pack_ready(),
                          "preparing": bool(running()), "data_dir": DATA_HOME, "log": LOG},
                         ensure_ascii=False, indent=1))
        return 0
    migrate()
    if not a.background:
        return prepare()
    if fonts_ready() and sfx_pack.pack_ready():
        say(a.quiet, f"字体和音效包都已就绪：{DATA_HOME}")
        return 0
    if running() or sfx_pack.downloading():
        say(a.quiet, f"字体和音效包正在后台准备，日志：{LOG}")
        return 0
    pid = spawn()
    say(a.quiet, f"字体和音效包未就绪，已在后台开始下载（约 70MB，pid {pid}），不影响其他步骤。日志：{LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
