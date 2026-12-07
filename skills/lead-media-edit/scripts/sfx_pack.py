# -*- coding: utf-8 -*-
"""现成音效素材：本地音效包 + 在线开放音效（Freesound via Openverse）。

选音效的顺序：偏好（用户自己的个人偏好；没有时用阿真推荐偏好）→ 音效包 manifest 同场景其余条目
→ 在线开放音效（sfx-map.json 里的 Openverse 兜底）→ 用户手动下载 → sfx_synth.py 兜底。
“每个场景默认用哪条”只由偏好文件决定，偏好文件来自 free-video-assets 的 口播偏好筛选.html。

python sfx_pack.py ensure --background
    开工时调用：音效包没装（或版本不对）就在后台下载 AzenYes/free-video-assets 固定版本的「音效包合集」
    到 ~/.claude/skill-data/lead-media-edit/sfx-pack/（约 28MB，全部 CC0；各 skill 副本共用，升级 skill 不重复下载），立即返回，不阻塞粗剪。已就绪或正在下载时什么都不做。
    本地已有旧版音效包时增量更新：逐个文件比对 git blob sha，相同的直接复用，只下载新增或变动的文件；
    接口不可达、变动超过六成或出错时自动改为整包下载。上游已删除的文件随之清掉，包目录里的个人偏好保留。
python sfx_pack.py ensure [--zip 手动下载的仓库zip] [--force]
    前台下载并安装（后台下载失败、或离线手动给 zip 时用）。
python sfx_pack.py status
    音效包状态：就绪 / 后台下载中 / 未安装 / 上次下载失败（附日志末尾）。
python sfx_pack.py pick-defaults <public/sfx> --cues src/sfx.json --credits 工作素材/素材来源.md
    把分镜用到的音效名转成 <public/sfx>/<名字>.wav；音效包还在后台下载时会等它下完。
    名字可带变体序号，如 whoosh_in.2：同场景换一条素材（多次出现同一动作时轮换，避免听起来一模一样）。
    找不到的列出来，退出码 2。
python sfx_pack.py list <场景名>
    列出音效包里该场景的全部素材（时长、个人偏好标记），手动挑选时用。
python sfx_pack.py prefs [import <口播音效个人偏好.md> | use-recommended]
    查看当前偏好来源 / 导入个人偏好 / 记下“不自己设置，用阿真推荐偏好”。
    个人偏好只有一份：音效包目录里的 口播音效个人偏好.md（~/.claude/skill-data/lead-media-edit/sfx-pack/，
    与偏好筛选页同目录）。口播偏好筛选.html 导出后直接存进这里即可；存在别处（如“下载”文件夹）的用 import 复制进来。
    音效包升级时会保留它；skill 更新、重装都不影响。只有手动删除整个音效包目录才会连它一起删掉。
    查看时首行为“偏好来源：个人偏好 / 阿真推荐偏好（用户已选择） / 未设置”，未设置时应提醒用户设置。
python sfx_pack.py search "whoosh" [--license cc0|commercial] [--max-dur 3] [-n 12]
    检索 Freesound 等开放音效（Openverse 接口，免 key），列出候选。
python sfx_pack.py fetch <openverse_id> --as whoosh_in --out public/sfx --credits 工作素材/素材来源.md [--remember]
    下载候选到 assets/sfx-online/ 缓存并转换；--remember 把它加入映射表，下次直接复用。
python sfx_pack.py pick --as <名字> (--pack <包内相对路径> | --file <本地文件> --author A --license L --source URL)
                        --out public/sfx --credits 工作素材/素材来源.md [--dur 秒]

输出统一为 48kHz 立体声 16-bit WAV，去掉开头静音，峰值 -3 dBFS（与 sfx_synth.py 一致，音效表里的建议音量可沿用）。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(SKILL_DIR, "assets")
ONLINE_DIR = os.path.join(ASSETS, "sfx-online")
MAP_PATH = os.path.join(ASSETS, "sfx-map.json")
# 音效包、下载锁与日志、个人偏好都放在用户目录下的 skill-data：不随 skill 目录走，
# 升级 skill、插件换版本目录、重装或同时装了几份 skill，都共用同一份，不重复下载。
DATA_HOME = os.path.join(os.path.expanduser("~"), ".claude", "skill-data", "lead-media-edit")
PACK_DIR = os.path.join(DATA_HOME, "sfx-pack")
LOCK_PATH = os.path.join(DATA_HOME, ".sfx-pack-download.lock")
LOG_PATH = os.path.join(DATA_HOME, ".sfx-pack-download.log")
LEGACY_PACK_DIR = os.path.join(ASSETS, "sfx-pack")  # 1.4.0 及以前放在 skill 目录里，首次运行时自动迁走
LEGACY_LOCK = os.path.join(ASSETS, ".sfx-pack-download.lock")
LEGACY_LOG = os.path.join(ASSETS, ".sfx-pack-download.log")

REPO = "AzenYes/free-video-assets"
PINNED = "4cd83c7a2d36ba43f2ceb6c60b2e685b8fbbe176"  # 升级音效包时改这里（包内自带默认偏好参考，无需另行同步）
PACK_SIZE = "约 28MB"
PACK_PREFIX = "音效包合集/"
AUDIO_EXT = (".wav", ".flac", ".ogg", ".mp3")
OPENVERSE = "https://api.openverse.org/v1/audio/"
UA = "lead-media-edit-sfx/1.1"
TARGET_PEAK_DB = -3.0
WAIT_SECONDS = 600          # pick 时等后台下载的上限
STALE_LOCK_SECONDS = 1800   # 锁文件超过这么久视为残留

PREFS_NAME = "口播音效个人偏好.md"
PREFS_HOME = os.path.join(PACK_DIR, PREFS_NAME)  # 个人偏好唯一位置：音效包目录，和 口播偏好筛选.html 放在一起
LEGACY_PREFS = os.path.join(DATA_HOME, PREFS_NAME)  # 1.4.0 的 prefs import 存在这里，运行时自动挪进音效包目录
CHOICE_PATH = os.path.join(DATA_HOME, "sfx-prefs-choice.json")  # 用户选择“用阿真推荐偏好”时写入
# 音效包自带的默认偏好参考（阿真本人筛选，由上游 free-video-assets 维护）；用户没有个人偏好时用它
RECOMMENDED_NAME = "口播音效默认偏好参考.md"
RECOMMENDED_PREFS = os.path.join(PACK_DIR, RECOMMENDED_NAME)


def log(*a):
    print(*a, flush=True)


def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=timeout)


def download(url, dst):
    with http_get(url, timeout=120) as r, open(dst, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got, last = 0, 0.0
        while True:
            buf = r.read(1 << 20)
            if not buf:
                break
            f.write(buf)
            got += len(buf)
            if time.time() - last > 2:
                last = time.time()
                pct = f" {got * 100 // total}%" if total else ""
                log(f"  已下载 {got / 1048576:.1f} MB{pct}")


# ---------------------------------------------------------------- 安装状态

def pack_ready():
    vf = os.path.join(PACK_DIR, ".version")
    if not os.path.exists(vf):
        return False
    return open(vf, encoding="utf-8").read().split()[0] == PINNED


def pid_alive(pid):
    if pid <= 0:
        return False
    if os.name == "nt":  # Windows 上 os.kill(pid, 0) 会结束进程，不能用
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def lock_info():
    try:
        return json.load(open(LOCK_PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def downloading():
    """有另一个进程正在下载时返回其锁信息。"""
    info = lock_info()
    if not info:
        return None
    if info.get("pid") == os.getpid():
        return None
    if time.time() - info.get("started", 0) > STALE_LOCK_SECONDS or not pid_alive(int(info.get("pid", 0))):
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass
        return None
    return info


def log_tail(n=3):
    if not os.path.exists(LOG_PATH):
        return ""
    lines = [s.rstrip() for s in open(LOG_PATH, encoding="utf-8", errors="replace") if s.strip()]
    return "\n".join(lines[-n:])


def wait_ready(timeout=WAIT_SECONDS):
    t0, last = time.time(), 0.0
    while downloading() and time.time() - t0 < timeout:
        if time.time() - last > 15:
            last = time.time()
            tail = log_tail(1)
            log(f"  音效包后台下载中…{('（' + tail.strip() + '）') if tail else ''}")
        time.sleep(2)
    return pack_ready()


# ---------------------------------------------------------------- ensure

def git_blob_sha(path):
    """与 git 对同一文件算出的 blob sha1 一致，用来判断本地文件和目标版本是否相同。"""
    h = hashlib.sha1()
    h.update(b"blob %d\0" % os.path.getsize(path))
    with open(path, "rb") as f:
        for buf in iter(lambda: f.read(1 << 20), b""):
            h.update(buf)
    return h.hexdigest()


def safe_rel(rel):
    return bool(rel) and not rel.startswith(("/", "\\")) and ".." not in rel.replace("\\", "/").split("/")


def stage_incremental(stage):
    """本地已有旧版音效包时增量更新：按 git blob sha 比对目标版本的每个文件，
    相同的直接从本地复制，只下载新增或变动的文件。不适用或出错返回 False，由调用方改走整包下载。"""
    if not os.path.exists(os.path.join(PACK_DIR, "manifest.json")):
        return False
    try:
        with http_get(f"https://api.github.com/repos/{REPO}/git/trees/{PINNED}?recursive=1", timeout=30) as r:
            tree = json.load(r)
        if tree.get("truncated"):
            raise ValueError("目录树过大，接口返回不完整")
        entries = [(e["path"][len(PACK_PREFIX):], e["sha"], e.get("size", 0)) for e in tree.get("tree", [])
                   if e.get("type") == "blob" and e["path"].startswith(PACK_PREFIX)]
        if not any(rel == "manifest.json" for rel, _, _ in entries):
            raise ValueError("目标版本里没有 音效包合集/manifest.json")
        reuse, fetch = [], []
        for rel, sha, size in entries:
            if not safe_rel(rel):
                continue
            local = os.path.join(PACK_DIR, *rel.split("/"))
            same = os.path.isfile(local) and os.path.getsize(local) == size and git_blob_sha(local) == sha
            (reuse if same else fetch).append((rel, sha, size))
        total = sum(sz for _, _, sz in entries) or 1
        need = sum(sz for _, _, sz in fetch)
        if need > total * 0.6:
            log(f"变动较大（需下载 {need / 1048576:.1f} MB），改为整包下载。")
            return False
        size = f"{need / 1048576:.1f} MB" if need >= 1048576 else f"{need / 1024:.0f} KB"
        log(f"增量更新到 {PINNED[:7]}：本地已有 {len(reuse)} 个相同文件直接复用，"
            f"只需下载 {len(fetch)} 个新增或变动文件（{size}）。")
        for rel, _, _ in reuse:
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(PACK_DIR, *rel.split("/")), dst)
        for i, (rel, sha, _) in enumerate(fetch, 1):
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            url = f"https://raw.githubusercontent.com/{REPO}/{PINNED}/" + urllib.parse.quote(PACK_PREFIX + rel)
            for attempt in range(3):
                try:
                    with http_get(url, timeout=60) as r, open(dst, "wb") as out:
                        shutil.copyfileobj(r, out)
                    if git_blob_sha(dst) != sha:
                        raise ValueError("校验不一致")
                    break
                except Exception as e:  # noqa: BLE001
                    if attempt == 2:
                        raise RuntimeError(f"{rel} 下载失败：{e}")
                    time.sleep(2 * (attempt + 1))
            log(f"  [{i}/{len(fetch)}] {rel}")
        return True
    except Exception as e:  # noqa: BLE001
        log(f"增量更新不可用（{e}），改为整包下载。")
        return False


def stage_zip(stage, work, zip_path=None):
    """整包下载（或用给定 zip）并把 音效包合集/ 解压到 stage。成功返回 True。"""
    if zip_path:
        zpath = zip_path
    else:
        zpath = os.path.join(work, "repo.zip")
        url = f"https://codeload.github.com/{REPO}/zip/{PINNED}"
        log(f"下载音效包（{PACK_SIZE}）：{url}")
        for attempt in range(3):
            try:
                download(url, zpath)
                break
            except Exception as e:  # noqa: BLE001
                log(f"下载失败（第 {attempt + 1} 次）：{e}")
                if attempt == 2:
                    log(f"可手动下载 https://github.com/{REPO}/archive/{PINNED}.zip 后用 ensure --zip 指定。")
                    return False
                time.sleep(5 * (attempt + 1))
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            name = info.filename
            if not info.flag_bits & 0x800:  # 未标 UTF-8 的条目按 cp437 读出了乱码
                try:
                    name = name.encode("cp437").decode("utf-8")
                except (UnicodeEncodeError, UnicodeDecodeError):
                    pass
            parts = name.split("/", 1)
            if len(parts) < 2 or not parts[1].startswith(PACK_PREFIX) or name.endswith("/"):
                continue
            rel = parts[1][len(PACK_PREFIX):]
            if not safe_rel(rel):
                continue
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out)
    return True


def install(zip_path=None):
    """装到 skill-data 下的 sfx-pack/：本地有旧版时增量更新（相同文件不重复下载），否则整包下载；
    先在临时目录组装并按 manifest 校验，通过后原子替换。成功返回 0。"""
    work = tempfile.mkdtemp(prefix="sfx-pack-")
    try:
        stage = os.path.join(work, "stage")
        ok = (not zip_path and stage_incremental(stage))
        if not ok:
            shutil.rmtree(stage, ignore_errors=True)
            if not stage_zip(stage, work, zip_path):
                return 1
        n = sum(1 for _, _, fs in os.walk(stage) for f in fs if f.lower().endswith(AUDIO_EXT))
        mf = os.path.join(stage, "manifest.json")
        if not os.path.exists(mf):
            log("下载内容里没有 音效包合集/manifest.json，版本不对或不完整，未安装。")
            return 1
        manifest = json.load(open(mf, encoding="utf-8"))
        lost = [it["path"] for it in manifest.get("items", [])
                if not os.path.exists(os.path.join(stage, *it["path"].split("/")))]
        expected = manifest.get("total_files") or len(manifest.get("items", []))
        if lost or n < expected:
            log(f"组装后 {n} 条音效（manifest 记 {expected} 条，缺 {len(lost)} 条），下载可能不完整，未安装。")
            return 1
        # 用户放在包目录里的个人偏好跟着保留
        old_prefs = os.path.join(PACK_DIR, PREFS_NAME)
        if os.path.exists(old_prefs):
            shutil.copy2(old_prefs, os.path.join(stage, PREFS_NAME))
        with open(os.path.join(stage, ".version"), "w", encoding="utf-8") as f:
            f.write(f"{PINNED} {n} {manifest.get('version', '')}\n")
        backup = PACK_DIR + ".old"
        if os.path.exists(backup):
            shutil.rmtree(backup)
        if os.path.exists(PACK_DIR):
            os.rename(PACK_DIR, backup)
        try:
            shutil.move(stage, PACK_DIR)
        except Exception:
            if os.path.exists(backup) and not os.path.exists(PACK_DIR):
                os.rename(backup, PACK_DIR)  # 放回原样，个人偏好不丢
            raise
        shutil.rmtree(backup, ignore_errors=True)
        log(f"音效包已安装：{PACK_DIR}（{n} 条，{manifest.get('license', '')}）。"
            f"试听：浏览器打开 音效试听.html；配置个人偏好：口播偏好筛选.html")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def keep_newer_prefs(src, dst):
    """src 存在且比 dst 新（或 dst 不存在）时，把 src 复制到 dst。"""
    if os.path.exists(src) and (not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        return True
    return False


def migrate_legacy_prefs():
    """1.4.0 的 prefs import 把个人偏好存在 skill-data 根目录；挪进音效包目录（那里没有或更旧时），再删掉外面这份。"""
    if not os.path.exists(LEGACY_PREFS):
        return
    try:
        if keep_newer_prefs(LEGACY_PREFS, PREFS_HOME):
            log(f"个人偏好已移到音效包目录：{PREFS_HOME}")
        os.remove(LEGACY_PREFS)
    except OSError as e:
        log(f"移动旧位置的个人偏好未完成（{e}）：{LEGACY_PREFS}")


def migrate_legacy_pack():
    """把旧版放在 skill 目录 assets/sfx-pack/ 的音效包迁到 skill-data。
    共享位置还没有音效包：整个搬过去（之后版本不同也只增量更新）；
    已经有了：旧位置里用户放的个人偏好如果更新就带过去，再删掉旧的重复副本。"""
    old = LEGACY_PACK_DIR
    if not os.path.isdir(old) or os.path.normcase(os.path.abspath(old)) == os.path.normcase(os.path.abspath(PACK_DIR)):
        return
    try:
        info = json.load(open(LEGACY_LOCK, encoding="utf-8"))
        if pid_alive(int(info.get("pid", 0))) and time.time() - info.get("started", 0) < STALE_LOCK_SECONDS:
            return  # 旧版脚本还在往旧位置下载，下次再迁
    except (OSError, ValueError):
        pass
    if downloading():
        return
    try:
        os.makedirs(DATA_HOME, exist_ok=True)
        if not os.path.exists(os.path.join(PACK_DIR, "manifest.json")):
            if os.path.exists(PACK_DIR):  # 没有 manifest 的目录：可能只放了先导入的个人偏好，带上再替换
                keep_newer_prefs(os.path.join(PACK_DIR, PREFS_NAME), os.path.join(old, PREFS_NAME))
                shutil.rmtree(PACK_DIR)
            shutil.move(old, PACK_DIR)
            log(f"音效包已从 skill 目录迁到 {PACK_DIR}（各 skill 副本共用，升级 skill 不再重复下载）。")
        else:
            keep_newer_prefs(os.path.join(old, PREFS_NAME), PREFS_HOME)
            shutil.rmtree(old)
            log(f"已删除 skill 目录里重复的旧音效包：{old}（统一使用 {PACK_DIR}）。")
        for f in (LEGACY_LOCK, LEGACY_LOG):
            if os.path.exists(f):
                os.remove(f)
    except OSError as e:
        log(f"迁移旧音效包未完成（{e}），本次直接使用 {PACK_DIR}。")


def install_locked(zip_path=None, force=False):
    """前台安装，带锁；已有别的进程在下载就等它。"""
    if pack_ready() and not force:
        return 0
    if not os.environ.get("LEAD_SFX_BG_CHILD") and downloading():  # 后台子进程自己不等自己
        log("音效包正在由另一个进程下载，等待完成…")
        if wait_ready():
            return 0
    os.makedirs(DATA_HOME, exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "started": time.time()}, f)
    try:
        return install(zip_path)
    finally:
        info = lock_info()
        if info and info.get("pid") == os.getpid():
            os.remove(LOCK_PATH)


def spawn_background(force=False):
    """起一个脱离当前终端的子进程去下载，立即返回。"""
    os.makedirs(DATA_HOME, exist_ok=True)
    cmd = [sys.executable, os.path.abspath(__file__), "ensure"] + (["--force"] if force else [])
    env = dict(os.environ, PYTHONIOENCODING="utf-8", LEAD_SFX_BG_CHILD="1")
    logf = open(LOG_PATH, "w", encoding="utf-8")
    logf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 后台下载开始\n")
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
    # 子进程启动后会自己写锁；先写一份，避免紧接着的 pick 误判为“未在下载”而重复下载
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        json.dump({"pid": p.pid, "started": time.time()}, f)
    return p.pid


def cmd_ensure(a):
    if pack_ready() and not a.force:
        log(f"音效包已就绪：{PACK_DIR}")
        return 0
    if a.background:
        info = downloading()
        if info:
            log(f"音效包已在后台下载（pid {info.get('pid')}），日志：{LOG_PATH}")
            return 0
        pid = spawn_background(a.force)
        log(f"音效包未就绪，已在后台开始下载（{PACK_SIZE}，pid {pid}），不影响其他步骤。"
            f"进度：python sfx_pack.py status；日志：{LOG_PATH}")
        return 0
    return install_locked(a.zip, a.force)


def cmd_status(a):
    if pack_ready():
        ver = open(os.path.join(PACK_DIR, ".version"), encoding="utf-8").read().split()
        log(f"就绪：{PACK_DIR}（{' '.join(ver[1:])} 条/版本，commit {PINNED[:7]}）")
        p, source = find_prefs()
        state = "（用户已选择）" if source == "recommended" else "（未设置个人偏好）" if source == "unset" else ""
        log(f"偏好来源：{prefs_label(source)}{state}{'：' + p if p else ''}")
        return 0
    info = downloading()
    if info:
        log(f"后台下载中（pid {info.get('pid')}，已 {int(time.time() - info.get('started', time.time()))} 秒）")
        tail = log_tail(2)
        if tail:
            log(tail)
        return 0
    if os.path.exists(os.path.join(PACK_DIR, ".version")):
        log(f"已安装的音效包版本过旧，需要更新到 {PINNED[:7]}：python sfx_pack.py ensure --background")
    else:
        log("未安装：python sfx_pack.py ensure --background")
    tail = log_tail(3)
    if tail:
        log("上次下载日志末尾：\n" + tail)
    return 1


def need_pack():
    """pick 之前调用：没就绪就等后台下载 / 前台补下载。返回是否可用。"""
    if pack_ready():
        return True
    if downloading():
        log("音效包正在后台下载，等待完成…")
        if wait_ready():
            return True
    log("音效包未就绪，前台下载…")
    return install_locked() == 0 and pack_ready()


# ---------------------------------------------------------------- 音效包索引与个人偏好

_manifest = None


def manifest():
    global _manifest
    if _manifest is None:
        p = os.path.join(PACK_DIR, "manifest.json")
        _manifest = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"items": []}
    return _manifest


def pack_index():
    """包内相对路径 -> 作者/许可/来源（取自 manifest.json）。"""
    return {it["path"]: {"title": it.get("title") or it.get("name", ""), "author": it.get("author", ""),
                         "license": it.get("license", ""), "license_url": it.get("license_url", ""),
                         "source": it.get("source_url", "")}
            for it in manifest().get("items", [])}


def scene_items(scene):
    return [it for it in manifest().get("items", []) if scene in it.get("scenes", [])]


def personal_prefs():
    env = os.environ.get("LEAD_SFX_PREFS")
    if env and os.path.exists(env):
        return env
    return PREFS_HOME if os.path.exists(PREFS_HOME) else None


def chose_recommended():
    try:
        return json.load(open(CHOICE_PATH, encoding="utf-8")).get("prefs") == "recommended"
    except (OSError, ValueError):
        return False


def find_prefs():
    """返回 (偏好文件, 来源)。来源：personal / recommended（用户已选择）/ unset（未设置，先用推荐偏好）。"""
    p = personal_prefs()
    if p:
        return p, "personal"
    if os.path.exists(RECOMMENDED_PREFS):
        return RECOMMENDED_PREFS, ("recommended" if chose_recommended() else "unset")
    return None, "unset"


def prefs_label(source):
    return {"personal": "个人偏好", "recommended": "阿真推荐偏好", "unset": "阿真推荐偏好"}[source]


_prefs = None


def prefs():
    """读 口播偏好筛选.html 导出的 md（末尾的 JSON 块）或同结构的 .json，返回 {场景: {default, alternatives, excluded}}。"""
    global _prefs
    if _prefs is None:
        _prefs = {}
        p, _ = find_prefs()
        if p:
            try:
                _prefs = parse_prefs(open(p, encoding="utf-8").read())
            except ValueError as e:
                log(f"偏好文件解析失败，已忽略：{p}（{e}）")
    return _prefs


def parse_prefs(text):
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    data = json.loads(blocks[-1] if blocks else text)
    scenes = data.get("scenes", data)
    if not isinstance(scenes, dict):
        raise ValueError("没有 scenes")
    return scenes


def split_variant(name):
    base, _, k = name.partition(".")
    return base, (int(k) if k.isdigit() and int(k) > 0 else 1)


def candidates(base, entry):
    """场景名 -> [(候选, 来自偏好?)]，已去重并剔除偏好里淘汰的条目。
    顺序：偏好默认 → 偏好备选 → 音效包同场景其余条目 → sfx-map.json 的在线兜底。"""
    pf = prefs().get(base) or {}
    excluded = {"pack:" + x for x in pf.get("excluded") or []}
    out, seen = [], set()

    def add(c, from_pref=False):
        if c and c not in seen and c not in excluded:
            seen.add(c)
            out.append((c, from_pref))

    if pf.get("default"):
        add("pack:" + pf["default"], True)
    for x in pf.get("alternatives") or []:
        add("pack:" + x, True)
    for it in scene_items(base):
        add("pack:" + it["path"])
    for c in (entry or {}).get("candidates", []):
        add(c)
    return out


# ---------------------------------------------------------------- 授权记录

def online_index():
    p = os.path.join(ONLINE_DIR, "index.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def save_online_index(idx):
    os.makedirs(ONLINE_DIR, exist_ok=True)
    json.dump(idx, open(os.path.join(ONLINE_DIR, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def record_credit(credits, name, info):
    """写 <credits>.json 并重新生成 <credits>（markdown 表）。"""
    if not credits:
        return
    os.makedirs(os.path.dirname(os.path.abspath(credits)), exist_ok=True)
    jpath = os.path.splitext(credits)[0] + ".json"
    data = json.load(open(jpath, encoding="utf-8")) if os.path.exists(jpath) else {}
    data[name] = info
    json.dump(data, open(jpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = ["# 音效素材来源", "",
             "本地音效包全部为 CC0（免署名，来源仅作溯源）；CC BY 素材必须在剪辑说明和发布简介里署名。"
             "标“需人耳确认”的音效是按名称/时长自动选的，交付前请人耳复听；来自个人偏好或阿真推荐偏好的已有人试听确认。", "",
             "| 音效名 | 素材 | 作者 | 许可 | 来源 | 渠道 | 需人耳确认 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for k in sorted(data):
        v = data[k]
        lic = f"[{v.get('license', '')}]({v['license_url']})" if v.get("license_url") else v.get("license", "")
        src = f"[链接]({v['source']})" if v.get("source") else ""
        lines.append(f"| {k} | {v.get('title', '')} | {v.get('author', '')} | {lic} | {src} | "
                     f"{v.get('channel', '')} | {'是' if v.get('auto') else ''} |")
    by = sorted({f"{v.get('title', '')} by {v.get('author', '')} ({v.get('license', '')})"
                 for v in data.values() if "BY" in v.get("license", "").upper()})
    if by:
        lines += ["", "## 署名文本（复制到发布简介）", ""] + [f"- {s}" for s in by]
    open(credits, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- 转换

def peak_db(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def convert(src, dst, dur=None):
    """去开头静音、可选截短（带 80ms 淡出）、峰值归一到 -3 dBFS，输出 48k 立体声 WAV。"""
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    tmp = dst + ".tmp.wav"
    af = ["aformat=sample_rates=48000:channel_layouts=stereo",
          "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.01"]
    if dur:
        af += [f"atrim=0:{dur}", f"afade=t=out:st={max(0, dur - 0.08)}:d=0.08"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", ",".join(af), "-ar", "48000", "-ac", "2",
                    "-c:a", "pcm_s16le", tmp], check=True)
    pk = peak_db(tmp)
    gain = 0.0 if pk is None else TARGET_PEAK_DB - pk
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_s16le", dst],
                   check=True)
    os.remove(tmp)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


# ---------------------------------------------------------------- 在线

def ov_detail(oid):
    with http_get(OPENVERSE + urllib.parse.quote(oid) + "/") as r:
        return json.load(r)


def fetch_online(oid):
    """下载到 assets/sfx-online/ 缓存，返回 (本地路径, 授权信息)。"""
    idx = online_index()
    if oid in idx and os.path.exists(os.path.join(ONLINE_DIR, idx[oid]["file"])):
        return os.path.join(ONLINE_DIR, idx[oid]["file"]), idx[oid]
    d = ov_detail(oid)
    ext = (d.get("filetype") or os.path.splitext(urllib.parse.urlparse(d["url"]).path)[1].lstrip(".") or "mp3")
    fname = f"{oid}.{ext}"
    os.makedirs(ONLINE_DIR, exist_ok=True)
    log(f"下载在线音效：{d.get('title')}（{d.get('source')}）")
    download(d["url"], os.path.join(ONLINE_DIR, fname))
    raw, ver = (d.get("license") or "").lower(), d.get("license_version") or ""
    lic = {"cc0": "CC0 1.0", "pdm": "Public Domain Mark"}.get(raw) or f"CC {raw.upper()} {ver}".strip()
    info = {"file": fname, "title": d.get("title", ""), "author": d.get("creator", ""), "license": lic,
            "license_url": d.get("license_url", ""), "source": d.get("foreign_landing_url", ""),
            "provider": d.get("source", ""), "duration": (d.get("duration") or 0) / 1000}
    idx[oid] = info
    save_online_index(idx)
    return os.path.join(ONLINE_DIR, fname), info


def cmd_search(a):
    q = {"q": a.query, "page_size": a.n}
    if a.license == "cc0":
        q["license"] = "cc0"
    else:
        q["license_type"] = "commercial"
    try:
        with http_get(OPENVERSE + "?" + urllib.parse.urlencode(q)) as r:
            d = json.load(r)
    except Exception as e:  # noqa: BLE001
        log(f"在线检索失败：{e}")
        return 1
    rows = []
    for it in d.get("results", []):
        dur = (it.get("duration") or 0) / 1000
        if a.max_dur and dur > a.max_dur:
            continue
        lic = (it.get("license") or "").upper()
        if lic.endswith(("NC", "ND")) or "-NC" in lic or "-ND" in lic or "NC-" in lic:
            continue
        rows.append(it)
        log(f"{it['id']}  {dur:5.2f}s  {lic:<6} {it.get('source', ''):<10} {it.get('title', '')[:48]}  by {it.get('creator', '')}")
    log(f"共 {d.get('result_count', 0)} 条结果，显示 {len(rows)} 条（已排除 NC/ND）。用 fetch <id> --as <名字> 取用。")
    return 0


# ---------------------------------------------------------------- 选取

def resolve(cand):
    """候选 -> (本地源文件, 授权信息, 渠道)。拿不到返回 None。"""
    kind, _, ref = cand.partition(":")
    if kind == "pack":
        p = os.path.join(PACK_DIR, *ref.split("/"))
        if pack_ready() and os.path.exists(p):
            info = dict(pack_index().get(ref, {}))
            info.setdefault("title", ref)
            return p, info, f"音效包：{ref}"
        return None
    if kind == "online":
        try:
            p, info = fetch_online(ref)
        except Exception as e:  # noqa: BLE001
            log(f"  在线候选 {ref} 获取失败：{e}")
            return None
        return p, dict(info), f"在线：{info.get('provider', '')} {ref}"
    return None


def place(src, info, channel, name, out, credits, dur=None, auto=True):
    d = convert(src, os.path.join(out, f"{name}.wav"), dur)
    info = {k: v for k, v in info.items() if k not in ("file", "duration")}
    info.update({"channel": channel, "auto": auto})
    record_credit(credits, name, info)
    log(f"  {name:<12} {d:5.2f}s  {info.get('license', '?'):<10} {channel}")


def cmd_pick_defaults(a):
    if not need_pack():
        log("音效包不可用（见上方日志），本次只用映射表里的在线候选。")
    mp = json.load(open(MAP_PATH, encoding="utf-8"))
    if a.cues:
        names = sorted({c[1] for c in json.load(open(a.cues, encoding="utf-8"))})
    elif a.names:
        names = a.names.split(",")
    else:
        names = sorted(k for k in mp if not k.startswith("_"))
    p, source = find_prefs()
    if prefs():
        log(f"使用{prefs_label(source)}：{p}")
        if source == "unset":
            log("提示：用户还没有设置个人偏好，本次先用阿真推荐偏好。设置方法见 python sfx_pack.py prefs。")
    missing = []
    for name in names:
        base, k = split_variant(name)
        entry = mp.get(base)
        cands = candidates(base, entry)
        cands = cands[k - 1:] + cands[:k - 1]  # 变体 .k 从第 k 个候选开始，取不到再往后找
        got = None
        for c, from_pref in cands:
            got = resolve(c)
            if got:
                break
        if not got:
            missing.append(name)
            continue
        src, info, channel = got
        if from_pref:
            channel = channel.replace("音效包：", f"音效包（{prefs_label(source)}）：", 1)
        place(src, info, channel, name, a.out, a.credits, dur=(entry or {}).get("dur"), auto=not from_pref)
    if missing:
        log("以下音效名在偏好、音效包和在线兜底里都没有可用素材：" + ", ".join(missing))
        log("下一步：用 search 在线检索并 fetch；仍没有合适的，请用户按 references/免费素材来源.md 手动下载后用 pick --file；"
            "都不行才用 sfx_synth.py 兜底，并在剪辑说明注明。")
        return 2
    return 0


def cmd_list(a):
    if not need_pack():
        return 1
    pf = prefs().get(a.scene) or {}
    mark = {pf.get("default"): "默认"}
    mark.update({x: "备选" for x in pf.get("alternatives") or []})
    mark.update({x: "淘汰" for x in pf.get("excluded") or []})
    items = scene_items(a.scene)
    if not items:
        ids = [s["id"] for s in manifest().get("scene_definitions", [])]
        log(f"音效包里没有场景 {a.scene}。可用场景：{', '.join(ids)}")
        return 1
    for it in items:
        log(f"{it['duration']:5.2f}s  {mark.get(it['path'], ''):<2}  {it['path']}")
    log(f"共 {len(items)} 条。取用：pick --as <名字> --pack <路径>")
    return 0


def cmd_prefs(a):
    if a.action == "import":
        if not a.file or not os.path.exists(a.file):
            log("用法：prefs import <口播音效个人偏好.md>")
            return 1
        try:
            scenes = parse_prefs(open(a.file, encoding="utf-8").read())
        except ValueError as e:
            log(f"解析失败：{e}")
            return 1
        if os.path.abspath(a.file) != os.path.abspath(PREFS_HOME):
            os.makedirs(PACK_DIR, exist_ok=True)  # 音效包还没下载时先建目录，安装时会保留它
            shutil.copyfile(a.file, PREFS_HOME)
        log(f"已导入个人偏好（{sum(1 for v in scenes.values() if v.get('default'))} 个场景有默认音效）：{PREFS_HOME}")
        return 0
    if a.action == "use-recommended":
        os.makedirs(DATA_HOME, exist_ok=True)
        json.dump({"prefs": "recommended", "chosen_at": time.strftime("%Y-%m-%d %H:%M:%S")},
                  open(CHOICE_PATH, "w", encoding="utf-8"), ensure_ascii=False)
        log(f"已记下：没有个人偏好时用阿真推荐偏好，以后不再提醒。之后导入个人偏好会自动优先。（{CHOICE_PATH}）")
        return 0
    p, source = find_prefs()
    if source == "personal":
        log(f"偏好来源：个人偏好（{p}）")
    elif source == "recommended":
        log(f"偏好来源：阿真推荐偏好（用户已选择；{p}）")
    else:
        log("偏好来源：未设置（选音效时先用阿真推荐偏好）")
        log(f"设置个人偏好：音效包就绪后用浏览器打开 {os.path.join(PACK_DIR, '口播偏好筛选.html')}，"
            f"逐组试听并选默认 / 备选 / 淘汰，导出 {PREFS_NAME} 并直接存进 {PACK_DIR}（和偏好筛选页同一目录）；"
            f"已存到别处的用 python sfx_pack.py prefs import <导出的文件>。")
        log("不想设置：python sfx_pack.py prefs use-recommended，固定用阿真推荐偏好，以后不再提醒。")
    if not p:
        return 0
    for sc, v in sorted(prefs().items()):
        log(f"  {sc:<11} 默认：{v.get('default') or '-'}  备选 {len(v.get('alternatives') or [])}  "
            f"淘汰 {len(v.get('excluded') or [])}")
    return 0


def cmd_fetch(a):
    try:
        src, info = fetch_online(a.id)
    except Exception as e:  # noqa: BLE001
        log(f"获取失败：{e}")
        return 1
    lic = info.get("license", "").upper()
    if "NC" in lic or "ND" in lic:
        log(f"许可 {lic} 不适合成片，已跳过。")
        return 1
    place(src, dict(info), f"在线：{info.get('provider', '')} {a.id}", a.name, a.out, a.credits, a.dur)
    if a.remember:
        mp = json.load(open(MAP_PATH, encoding="utf-8"))
        e = mp.setdefault(split_variant(a.name)[0], {"candidates": []})
        c = f"online:{a.id}"
        if c not in e["candidates"]:
            e["candidates"].insert(0, c)
        json.dump(mp, open(MAP_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        log(f"已加入映射表：{a.name} <- {c}")
    return 0


def cmd_pick(a):
    if a.pack:
        if not need_pack():
            return 1
        got = resolve("pack:" + a.pack)
        if not got:
            log(f"音效包里没有：{a.pack}（用 list <场景名> 查看可用路径）")
            return 1
        place(*got, a.name, a.out, a.credits, a.dur, auto=False)
    else:
        if not (a.file and a.license):
            log("--file 需要同时给 --license（以及 --author / --source）")
            return 1
        info = {"title": os.path.basename(a.file), "author": a.author or "", "license": a.license,
                "source": a.source or ""}
        place(a.file, info, "用户手动下载", a.name, a.out, a.credits, a.dur, auto=False)
    return 0


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ensure")
    p.add_argument("--zip")
    p.add_argument("--force", action="store_true")
    p.add_argument("--background", action="store_true")
    sub.add_parser("status")
    p = sub.add_parser("pick-defaults")
    p.add_argument("out")
    p.add_argument("--cues")
    p.add_argument("--names")
    p.add_argument("--credits")
    p = sub.add_parser("list")
    p.add_argument("scene")
    p = sub.add_parser("prefs")
    p.add_argument("action", nargs="?", choices=["show", "import", "use-recommended"], default="show")
    p.add_argument("file", nargs="?")
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--license", choices=["cc0", "commercial"], default="cc0")
    p.add_argument("--max-dur", type=float)
    p.add_argument("-n", type=int, default=12)
    p = sub.add_parser("fetch")
    p.add_argument("id")
    p.add_argument("--as", dest="name", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--credits")
    p.add_argument("--dur", type=float)
    p.add_argument("--remember", action="store_true")
    p = sub.add_parser("pick")
    p.add_argument("--as", dest="name", required=True)
    p.add_argument("--pack")
    p.add_argument("--file")
    p.add_argument("--author")
    p.add_argument("--license")
    p.add_argument("--source")
    p.add_argument("--out", required=True)
    p.add_argument("--credits")
    p.add_argument("--dur", type=float)
    a = ap.parse_args()
    migrate_legacy_pack()
    migrate_legacy_prefs()
    fn = {"ensure": cmd_ensure, "status": cmd_status, "pick-defaults": cmd_pick_defaults, "list": cmd_list,
          "prefs": cmd_prefs, "search": cmd_search, "fetch": cmd_fetch, "pick": cmd_pick}[a.cmd]
    sys.exit(fn(a))


if __name__ == "__main__":
    main()
