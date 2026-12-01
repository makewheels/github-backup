#!/usr/bin/env python3
"""把 GitHub 仓库里的「数据文件」导出来（代码留在 git 里不动）。

用法：
    python3 export_data.py --date 2026.11.21 --top 12
    python3 export_data.py --date 2026.11.21 --repos gta6-gift-card geektime-courses

输出目录默认 ~/Library/Mobile Documents/com~apple~CloudDocs/GitHub数据-<日期>/
每个文件保留仓库内相对路径；内容完全相同的重复文件只留一份，清单里注明。
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

DATA_EXT = {"mp4", "mov", "avi", "mkv", "mp3", "m4a", "wav", "flac", "pdf", "zip", "rar", "7z",
            "tar", "gz", "dmg", "iso", "apk", "bin", "pt", "onnx", "pth", "ckpt", "h5", "pkl",
            "unitypackage", "psd", "ai", "blend", "fbx", "obj", "glb", "gltf", "dll", "so", "a",
            "db", "sqlite", "xlsx", "docx", "pptx", "jpg", "jpeg", "png", "webp", "tif", "tiff"}
MIN_SIZE = 500_000
LOCAL_ROOTS = [Path.home() / "workspace"]
ICLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"


def gh(*args):
    last = None
    for attempt in range(4):
        try:
            return subprocess.check_output(["gh", *args], stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as error:
            last = error
            time.sleep(2 * (attempt + 1))
    raise last


def repos_list(limit=None):
    out, page = [], 1
    while True:
        batch = json.loads(gh("api", f"user/repos?per_page=100&page={page}",
                              "--jq", "[.[]|{name,private,size,pushed_at,default_branch}]"))
        if not batch:
            break
        out += batch
        page += 1
        if len(batch) < 100:
            break
    if limit:
        out = sorted(out, key=lambda r: -(r["size"] or 0))[:limit]
    return out


def local_path(name):
    for root in LOCAL_ROOTS:
        hits = list(root.glob(f"**/{name}"))
        for hit in hits:
            if (hit / ".git").exists():
                return hit
    return None


def tree(name, branch):
    for br in (branch, "main", "master"):
        if not br:
            continue
        try:
            return json.loads(gh("api", f"repos/makewheels/{name}/git/trees/{br}?recursive=1",
                                 "--jq", ".tree"))
        except subprocess.CalledProcessError:
            continue
    return []


def download(name, path, dest, private):
    from urllib.parse import quote
    dest.parent.mkdir(parents=True, exist_ok=True)
    if private:
        with open(dest, "wb") as fh:
            subprocess.run(["gh", "api", f"repos/makewheels/{name}/contents/{quote(path)}",
                            "-H", "Accept: application/vnd.github.raw"], stdout=fh, check=True)
    else:
        subprocess.run(["curl", "-sSL", "--retry", "3", "-m", "600", "-o", str(dest),
                        f"https://raw.githubusercontent.com/makewheels/{name}/HEAD/{quote(path)}"], check=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026.11.21")
    ap.add_argument("--top", type=int, default=0, help="只处理最大的 N 个仓库")
    ap.add_argument("--repos", nargs="*", help="指定仓库名")
    ap.add_argument("--min-mb", type=float, default=0.5)
    args = ap.parse_args()

    outdir = ICLOUD / f"GitHub数据-{args.date}"
    outdir.mkdir(parents=True, exist_ok=True)
    cache = Path("/tmp/gh-export-cache"); cache.mkdir(exist_ok=True)

    repos = repos_list()
    if args.repos:
        repos = [r for r in repos if r["name"] in set(args.repos)]
    elif args.top:
        repos = sorted(repos, key=lambda r: -(r["size"] or 0))[:args.top]
    else:
        repos = [r for r in repos if (r["size"] or 0) >= 5 * 1024]

    manifest, seen = [], {}
    min_bytes = args.min_mb * 1_000_000
    for repo in repos:
        name = repo["name"]
        files = [f for f in tree(name, repo.get("default_branch"))
                 if f["type"] == "blob" and f.get("size", 0) >= min_bytes
                 and f["path"].rsplit(".", 1)[-1].lower() in DATA_EXT]
        if not files:
            continue
        local = local_path(name)
        print(f"[{name}] {len(files)} 个数据文件" + ("（本地）" if local else "（下载）"), flush=True)
        for f in files:
            rel, size = f["path"], f.get("size", 0)
            dest = outdir / name / rel
            try:
                if dest.exists() and dest.stat().st_size == size:
                    manifest.append({"repo": name, "path": rel, "size": size, "status": "已导出（此前）"})
                    continue
                if local and (local / rel).exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(local / rel, dest)
                else:
                    download(name, rel, dest, repo["private"])
            except Exception as error:
                manifest.append({"repo": name, "path": rel, "size": size, "status": f"失败 {type(error).__name__}"})
                print("  !", rel, type(error).__name__, flush=True)
                continue
            digest = sha(dest)
            if digest in seen:
                keep = seen[digest]
                manifest.append({"repo": name, "path": rel, "size": size,
                                 "status": f"重复，同 {keep['repo']}/{keep['path']}"})
                dest.unlink()
            else:
                seen[digest] = {"repo": name, "path": rel}
                manifest.append({"repo": name, "path": rel, "size": size, "status": "已导出"})

    # 全目录去重：跨仓库、跨路径，内容相同只留一份（保留路径最短的那个）
    kept, dropped = {}, []
    for path in sorted(outdir.rglob("*")):
        if not path.is_file() or path.name in {"清单.md", "清单.json", "README.md"}:
            continue
        digest = sha(path)
        relative = path.relative_to(outdir)
        if digest in kept:
            dropped.append({"repo": relative.parts[0], "path": "/".join(relative.parts[1:]),
                            "size": path.stat().st_size,
                            "status": f"重复，同 {kept[digest]}"})
            path.unlink()
        else:
            kept[digest] = "/".join(relative.parts)
    manifest.extend(dropped)
    if dropped:
        print(f"全局去重：删除 {len(dropped)} 个重复文件", flush=True)

    (outdir / "清单.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# GitHub 数据导出 {args.date}", "",
             f"共 {len(manifest)} 个文件，其中保留 {sum(1 for m in manifest if m['status'].startswith('已导出'))} 个。", "",
             "| 仓库 | 文件 | 大小 | 状态 |", "|---|---|---|---|"]
    for m in sorted(manifest, key=lambda m: -m["size"]):
        lines.append(f"| {m['repo']} | `{m['path']}` | {m['size']/1048576:.1f}MB | {m['status']} |")
    (outdir / "清单.md").write_text("\n".join(lines), encoding="utf-8")
    total = sum(f.stat().st_size for f in outdir.rglob("*") if f.is_file())
    print(f"\n完成：{total/1048576:.0f}MB 已写入 {outdir}", flush=True)


if __name__ == "__main__":
    main()