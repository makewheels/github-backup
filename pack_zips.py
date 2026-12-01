#!/usr/bin/env python3
"""把导出的数据按「仓库」分别打成 zip，并按年份分文件夹。

输出：<导出目录>-zip/<年份>/<仓库名>.zip
年份取该仓库最后一次推送的年份（可在清单里核对）。
"""
import json, shutil, subprocess, zipfile
from pathlib import Path

CLOUD = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"
SRC = CLOUD / "GitHub数据-2026.11.21"
OUT = CLOUD / "GitHub数据-2026.11.21-zip"


def repo_years():
    years = {}
    page = 1
    while True:
        batch = json.loads(subprocess.check_output(
            ["gh", "api", f"user/repos?per_page=100&page={page}",
             "--jq", "[.[]|{name,created_at,pushed_at}]"]))
        if not batch:
            break
        for r in batch:
            years[r["name"]] = {"created": r["created_at"][:4], "pushed": r["pushed_at"][:4]}
        page += 1
        if len(batch) < 100:
            break
    return years


def main():
    years = repo_years()
    OUT.mkdir(parents=True, exist_ok=True)
    report = []
    for folder in sorted(p for p in SRC.iterdir() if p.is_dir()):
        name = folder.name
        info = years.get(name, {})
        year = info.get("pushed") or "未知年份"
        target_dir = OUT / year
        target_dir.mkdir(exist_ok=True)
        target = target_dir / f"{name}.zip"
        files = [f for f in folder.rglob("*") if f.is_file()]
        if not files:
            continue
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for f in files:
                archive.write(f, f.relative_to(folder))
        report.append({"repo": name, "zip": str(target.relative_to(OUT)),
                       "files": len(files), "raw_mb": sum(f.stat().st_size for f in files) / 1048576,
                       "zip_mb": target.stat().st_size / 1048576,
                       "created": info.get("created"), "pushed": info.get("pushed")})
        print(f"{name:36} → {year}/{name}.zip  {report[-1]['zip_mb']:.1f}MB", flush=True)
    (OUT / "zip清单.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(r["zip_mb"] for r in report)
    print(f"\n共 {len(report)} 个 zip，合计 {total:.0f}MB → {OUT}", flush=True)


if __name__ == "__main__":
    main()