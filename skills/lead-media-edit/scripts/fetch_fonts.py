#!/usr/bin/env python
"""字体获取：大体积字体不随 skill 分发，下载到 ~/.claude/skill-data/lead-media-edit/fonts/。
放在 skill-data 而不是 skill 目录：升级 skill、插件换版本目录、重装或同时装了几份 skill 都共用，不重复下载。
安装或更新工具包后由 scripts/setup.py 在后台预先下载；缺了也会在用到时自动补下载。

清单：assets/fonts/fonts.json（IBM Plex Sans SC 1.1.0、Noto Serif SC 2.003，SIL OFL 1.1）。
Inter 体积小，随 skill 分发，留在 assets/fonts/，不在清单里。

用法：
  python fetch_fonts.py --check            # 输出 JSON：哪些字体已就绪
  python fetch_fonts.py --fetch            # 下载默认需要的 3 个字体（约 40 MB）：Plex SemiBold、Plex Medium、Noto Serif SC
  python fetch_fonts.py --fetch --all      # 另加其余 6 个备用字重的 Plex（约 40 MB）
  python fetch_fonts.py --install <文件夹或zip>   # 网络不通时：手动下载后按文件名安装

其他脚本通过 ensure(文件名) 取字体：已有就直接用，缺了自动下载，下载失败会列出地址并退出。
查找顺序：环境变量 LEAD_FONT_DIR → ~/.claude/skill-data/lead-media-edit/fonts/
→ ~/.claude/skill-data/lead-knowledge-animation/fonts/（知识讲解动画下载的 IBM Plex，共用）→ <skill>/assets/fonts/。
旧版下载在 <skill>/assets/fonts/ 的大字体，首次运行时自动挪到 skill-data。
"""
import glob, hashlib, json, os, shutil, sys, tempfile, time, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED_DIR = os.path.normpath(os.path.join(HERE, "..", "assets", "fonts"))  # Inter、许可、清单，随 skill 分发
FONT_DIR = os.path.join(os.path.expanduser("~"), ".claude", "skill-data", "lead-media-edit", "fonts")  # 下载的大字体
# 知识讲解动画下载的 IBM Plex（同一版本同一地址），只读共用
SHARED_DIRS = [os.path.join(os.path.expanduser("~"), ".claude", "skill-data", "lead-knowledge-animation", "fonts")]
MANIFEST = os.path.join(BUNDLED_DIR, "fonts.json")
_migrated = False


def migrate_legacy():
    """旧版把下载的大字体放在 skill 目录 assets/fonts/；挪到 skill-data（那里已有就删掉旧的重复文件）。"""
    global _migrated
    if _migrated:
        return
    _migrated = True
    try:
        names = [e["file"] for e in manifest()["fonts"]]
    except (OSError, ValueError):
        return
    moved = 0
    for name in names:
        old = os.path.join(BUNDLED_DIR, name)
        if not os.path.isfile(old):
            continue
        try:
            new = os.path.join(FONT_DIR, name)
            if os.path.isfile(new) and os.path.getsize(new) > 0:
                os.remove(old)
            else:
                os.makedirs(FONT_DIR, exist_ok=True)
                shutil.move(old, new)
                moved += 1
        except OSError as ex:
            print(f"  ! 挪动旧字体 {name} 未完成：{ex}", file=sys.stderr)
    if moved:
        print(f"已把 {moved} 个字体从 skill 目录挪到 {FONT_DIR}（各 skill 副本共用）", file=sys.stderr)


def manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def locate(name):
    migrate_legacy()
    for d in [os.environ.get("LEAD_FONT_DIR"), FONT_DIR, *SHARED_DIRS, BUNDLED_DIR]:
        if d:
            p = os.path.join(d, name)
            if os.path.isfile(p) and os.path.getsize(p) > 0:
                return p
    return None


def _valid(p, sha=None):
    try:
        from fontTools.ttLib import TTFont
    except ImportError:  # 刚安装工具包、还没装 Python 依赖时（如安装后的后台预下载），退回检查文件头
        with open(p, "rb") as f:
            head = f.read(4)
        if head not in (b"OTTO", b"\x00\x01\x00\x00", b"true", b"ttcf"):
            return False
        TTFont = None
    try:
        if TTFont:
            TTFont(p, lazy=True)["name"]
    except Exception:
        return False
    if sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != sha:
            print(f"  ! {os.path.basename(p)} 的 SHA-256 与清单不同（上游可能更新过），已按有效字体接受", file=sys.stderr)
    return True


def fetch(entries):
    miss = [e for e in entries if not locate(e["file"])]
    if not miss:
        return True
    os.makedirs(FONT_DIR, exist_ok=True)
    print(f"下载 {len(miss)} 个字体到 {FONT_DIR}（只下一次）", file=sys.stderr)
    fails = []
    for i, e in enumerate(miss, 1):
        dst = os.path.join(FONT_DIR, e["file"])
        tmp = f"{dst}.{os.getpid()}.part"  # 带进程号：后台预下载和用到时的补下载可能同时进行
        for attempt in range(3):
            try:
                t0 = time.time()
                req = urllib.request.Request(e["url"], headers={"User-Agent": "lead-fonts"})
                with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as o:
                    shutil.copyfileobj(r, o, 1 << 20)
                if not _valid(tmp, e.get("sha256")):
                    raise ValueError("下载的文件不是有效字体")
                os.replace(tmp, dst)
                print(f"  ✓ [{i}/{len(miss)}] {e['file']}  {os.path.getsize(dst) >> 20} MB  {time.time() - t0:.0f}s", file=sys.stderr)
                break
            except Exception as ex:
                if os.path.exists(tmp):
                    os.remove(tmp)
                if attempt == 2:
                    fails.append(e)
                    print(f"  ✗ {e['file']}：{ex}", file=sys.stderr)
                else:
                    time.sleep(2)
    if fails:
        print("\n有字体没下载成功。可稍后重跑，或手动下载后用 --install 安装：", file=sys.stderr)
        for e in fails:
            print(f"  {e['url']}", file=sys.stderr)
        return False
    return True


def ensure(name):
    """返回字体绝对路径；缺失则自动下载。清单外的文件（如随 skill 分发的 Inter）只查本地。"""
    p = locate(name)
    if p:
        return p
    entry = next((e for e in manifest()["fonts"] if e["file"] == name), None)
    if entry and fetch([entry]):
        return locate(name)
    raise SystemExit(f"找不到字体 {name}：运行 python {os.path.join(HERE, 'fetch_fonts.py')} --fetch，"
                     f"或手动下载后用 --install 安装（见 skill 的 assets/fonts/README.md）")


def check(m):
    have = {e["file"]: locate(e["file"]) for e in m["fonts"]}
    return {"default_ready": all(have[e["file"]] for e in m["fonts"] if e["default"]),
            "missing": [k for k, v in have.items() if not v],
            "found": {k: v for k, v in have.items() if v}, "download_dir": FONT_DIR}


def install(src, m):
    tmp = None
    if zipfile.is_zipfile(src):
        tmp = tempfile.mkdtemp()
        zipfile.ZipFile(src).extractall(tmp)
        src = tmp
    want = {e["file"] for e in m["fonts"]}
    os.makedirs(FONT_DIR, exist_ok=True)
    n = 0
    for p in glob.glob(os.path.join(src, "**", "*"), recursive=True):
        if os.path.basename(p) in want:
            shutil.copy(p, os.path.join(FONT_DIR, os.path.basename(p)))
            n += 1
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"已安装 {n} 个字体到 {FONT_DIR}")
    print(json.dumps(check(m), ensure_ascii=False, indent=1))


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--all", action="store_true", help="--fetch 时连备用字重一起下载")
    ap.add_argument("--install")
    a = ap.parse_args()
    m = manifest()
    if a.check:
        print(json.dumps(check(m), ensure_ascii=False, indent=1))
    elif a.fetch:
        sys.exit(0 if fetch([e for e in m["fonts"] if a.all or e["default"]]) else 1)
    elif a.install:
        install(a.install, m)
    else:
        ap.error("需要 --check / --fetch / --install")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
