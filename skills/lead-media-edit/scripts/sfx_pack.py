# -*- coding: utf-8 -*-
"""现成音效素材：本地音效包 + 在线开放音效（Freesound via Openverse）。

选音效的顺序：本地音效包 → 免费素材库里能程序检索的在线来源 → 用户手动下载 → sfx_synth.py 兜底。

python sfx_pack.py ensure [--zip 手动下载的仓库zip] [--force]
    首次使用时下载 AzenYes/free-video-assets 固定版本的「音效包合集」到 assets/sfx-pack/（约 114MB）。
python sfx_pack.py pick-defaults <public/sfx> --cues src/sfx.json --credits 工作素材/素材来源.md
    按 assets/sfx-map.json 把分镜用到的音效名转成 <public/sfx>/<名字>.wav；找不到的列出来，退出码 2。
python sfx_pack.py search "whoosh" [--license cc0|commercial] [--max-dur 3] [-n 12]
    检索 Freesound 等开放音效（Openverse 接口，免 key），列出候选。
python sfx_pack.py fetch <openverse_id> --as whoosh_in --out public/sfx --credits 工作素材/素材来源.md [--remember]
    下载候选到 assets/sfx-online/ 缓存并转换；--remember 把它加入映射表，下次直接复用。
python sfx_pack.py pick --as <名字> (--pack <包内相对路径> | --file <本地文件> --author A --license L --source URL)
                        --out public/sfx --credits 工作素材/素材来源.md [--dur 秒]

输出统一为 48kHz 立体声 16-bit WAV，去掉开头静音，峰值 -3 dBFS（与 sfx_synth.py 一致，音效表里的建议音量可沿用）。
"""
import argparse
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
PACK_DIR = os.path.join(ASSETS, "sfx-pack")
ONLINE_DIR = os.path.join(ASSETS, "sfx-online")
MAP_PATH = os.path.join(ASSETS, "sfx-map.json")

REPO = "AzenYes/free-video-assets"
PINNED = "6fe8057b25910ff1b4e56598145d205b5b2ac712"  # 升级音效包时改这里并核对 EXPECTED
EXPECTED = 382
PACK_PREFIX = "音效包合集/"
AUDIO_EXT = (".wav", ".flac", ".ogg", ".mp3")
OPENVERSE = "https://api.openverse.org/v1/audio/"
UA = "lead-media-edit-sfx/1.0"
TARGET_PEAK_DB = -3.0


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


# ---------------------------------------------------------------- ensure

def pack_ready():
    vf = os.path.join(PACK_DIR, ".version")
    if not os.path.exists(vf):
        return False
    return open(vf, encoding="utf-8").read().split()[0] == PINNED


def cmd_ensure(a):
    if pack_ready() and not a.force:
        log(f"音效包已就绪：{PACK_DIR}")
        return 0
    work = tempfile.mkdtemp(prefix="sfx-pack-")
    try:
        if a.zip:
            zpath = a.zip
        else:
            zpath = os.path.join(work, "repo.zip")
            url = f"https://codeload.github.com/{REPO}/zip/{PINNED}"
            log(f"首次使用，下载音效包（约 114MB）：{url}")
            try:
                download(url, zpath)
            except Exception as e:  # noqa: BLE001
                log(f"下载失败：{e}\n可手动下载 https://github.com/{REPO}/archive/{PINNED}.zip 后用 --zip 指定。")
                return 1
        stage = os.path.join(work, "stage")
        n = 0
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
                if not rel or rel.startswith(("/", "\\")) or ".." in rel.replace("\\", "/").split("/"):
                    continue
                dst = os.path.join(stage, *rel.split("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with z.open(info) as src, open(dst, "wb") as out:
                    shutil.copyfileobj(src, out)
                if rel.lower().endswith(AUDIO_EXT):
                    n += 1
        if n < EXPECTED:
            log(f"解压后只有 {n} 条音效（应为 {EXPECTED}），压缩包可能不完整，未安装。")
            return 1
        with open(os.path.join(stage, ".version"), "w", encoding="utf-8") as f:
            f.write(f"{PINNED} {n}\n")
        if os.path.exists(PACK_DIR):
            shutil.rmtree(PACK_DIR)
        shutil.move(stage, PACK_DIR)
        log(f"音效包已安装：{PACK_DIR}（{n} 条）。试听：浏览器打开 音效试听.html")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ---------------------------------------------------------------- 授权信息

_pack_index = None


def pack_index():
    """解析 assets/sfx-pack/README.md：包内相对路径 -> 作者/许可/来源。"""
    global _pack_index
    if _pack_index is None:
        _pack_index = {}
        readme = os.path.join(PACK_DIR, "README.md")
        if os.path.exists(readme):
            row = re.compile(r"^\| \[([^\]]+)\]\([^)]*\) \| ([^|]*) \| ([^|]*) \| \[([^\]]+)\]\(([^)]*)\) \| \[[^\]]*\]\(([^)]*)\)")
            for line in open(readme, encoding="utf-8"):
                m = row.match(line)
                if m:
                    rel, orig, author, lic, lic_url, src = (s.strip() for s in m.groups())
                    _pack_index[rel] = {"title": orig, "author": author, "license": lic,
                                        "license_url": lic_url, "source": src}
    return _pack_index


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
             "CC BY 素材必须在剪辑说明和发布简介里署名；标“需人耳确认”的音效是按名称/时长自动选的，交付前请人耳复听。", "",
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
    info ={"file": fname, "title": d.get("title", ""), "author": d.get("creator", ""), "license": lic,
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
    """映射表候选 -> (本地源文件, 授权信息, 渠道)。拿不到返回 None。"""
    kind, _, ref = cand.partition(":")
    if kind == "pack":
        p = os.path.join(PACK_DIR, *ref.split("/"))
        if os.path.exists(p):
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
    if not pack_ready():
        log("音效包未安装，先运行：python sfx_pack.py ensure")
        return 1
    mp = json.load(open(MAP_PATH, encoding="utf-8"))
    if a.cues:
        names = sorted({c[1] for c in json.load(open(a.cues, encoding="utf-8"))})
    elif a.names:
        names = a.names.split(",")
    else:
        names = sorted(k for k in mp if not k.startswith("_"))
    missing = []
    for name in names:
        entry = mp.get(name)
        got = None
        for cand in (entry or {}).get("candidates", []):
            got = resolve(cand)
            if got:
                break
        if not got:
            missing.append(name)
            continue
        place(*got, name, a.out, a.credits, dur=(entry or {}).get("dur"))
    if missing:
        log("以下音效名在音效包和映射表里都没有可用素材：" + ", ".join(missing))
        log("下一步：用 search 在线检索并 fetch；仍没有合适的，请用户按 references/免费素材来源.md 手动下载后用 pick --file；"
            "都不行才用 sfx_synth.py 兜底，并在剪辑说明注明。")
        return 2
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
        e = mp.setdefault(a.name, {"candidates": []})
        c = f"online:{a.id}"
        if c not in e["candidates"]:
            e["candidates"].insert(0, c)
        json.dump(mp, open(MAP_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        log(f"已加入映射表：{a.name} <- {c}")
    return 0


def cmd_pick(a):
    if a.pack:
        got = resolve("pack:" + a.pack)
        if not got:
            log(f"音效包里没有：{a.pack}（先 ensure）")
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ensure")
    p.add_argument("--zip")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("pick-defaults")
    p.add_argument("out")
    p.add_argument("--cues")
    p.add_argument("--names")
    p.add_argument("--credits")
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
    fn = {"ensure": cmd_ensure, "pick-defaults": cmd_pick_defaults, "search": cmd_search,
          "fetch": cmd_fetch, "pick": cmd_pick}[a.cmd]
    sys.exit(fn(a))


if __name__ == "__main__":
    main()
