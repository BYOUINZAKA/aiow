#!/usr/bin/env python3
"""NGOW 对局日志文件全自动归档器（基于游戏原生 Workshop 日志文件）。

开启游戏内「启用地图工坊查看器」+「启用地图工坊查看器日志文件」后，
每局结束客户端会自动落盘至 Documents/Overwatch/Workshop/Log_*.txt：
- 本脚本自动定位该目录（兼容 Windows OneDrive 文档重定向），默认启动时跳过目录内已有旧文件，仅监听并归档运行期间新产生的对局日志；
- 如需手动补扫历史未归档日志，可显式传入 --scan；
- 检测到新日志并确认写入稳定后，按 [NGOW] 行内容 SHA-1 去重，归档至 raw/*.txt（首行附 # META）与 parsed/*.json；
- 若 app.ow 存在未提交改动，自动在 snapshots/ 保存 .patch 快照（按哈希去重）。
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
REPO_ROOT = PROJECT_DIR.parent.parent
APP_OW = PROJECT_DIR / "app.ow"
LOGS_DIR = PROJECT_DIR / "match_logs"
RAW_DIR = LOGS_DIR / "raw"
PARSED_DIR = LOGS_DIR / "parsed"
SNAPSHOTS_DIR = LOGS_DIR / "snapshots"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from parse_match_log import format_summary, parse_log  # noqa: E402

NGOW_LINE_RE = re.compile(r"(\[NGOW\].+)$")
MAP_RE = re.compile(r"\[NGOW\]\s*(?:MATCH\s*\|[^|]*\bmap=|M\|)([^|\r\n]+)")
INVALID_FILENAME_RE = re.compile(r'[<>:"/\\|?*\s]+')


def beep_success() -> None:
    if sys.platform == "win32":
        try:
            import winsound

            winsound.Beep(880, 110)
            winsound.Beep(1175, 160)
        except RuntimeError:
            pass


def detect_workshop_log_dir() -> Path:
    candidates: list[Path] = []
    if sys.platform == "win32":
        try:
            buf = ctypes.create_unicode_buffer(260)
            # CSIDL_PERSONAL (0x0005) returns the actual Documents path (including OneDrive redirection)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                candidates.append(Path(buf.value) / "Overwatch" / "Workshop")
        except (AttributeError, OSError):
            pass

    home = Path.home()
    candidates.extend([
        home / "Documents" / "Overwatch" / "Workshop",
        home / "OneDrive" / "Documents" / "Overwatch" / "Workshop",
        home / "OneDrive" / "文档" / "Overwatch" / "Workshop",
    ])
    for cand in candidates:
        if cand.is_dir():
            return cand
    return candidates[0]


def extract_ngow_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        m = NGOW_LINE_RE.search(raw.strip())
        if m:
            lines.append(m.group(1).strip())
    return lines


def is_valid_match_log(ngow_lines: list[str]) -> bool:
    has_match = any(line.startswith(("[NGOW] MATCH", "[NGOW] M|")) for line in ngow_lines)
    has_player = any(line.startswith(("[NGOW] PLAYER", "[NGOW] P|")) for line in ngow_lines)
    return has_match and has_player


K_PLAIN_DMG_RE = re.compile(r"^(\[NGOW\]\s*K\|(?:[^|]*\|){5})([^|*#\r\n]+)$")


def _normalize_ngow_lines_for_digest(ngow_lines: list[str]) -> list[str]:
    plain = [m.group(2).strip() for ln in ngow_lines if (m := K_PLAIN_DMG_RE.match(ln))]
    decs = [s for s in plain if "." in s]
    is_bugged = (
        bool(decs)
        and all(re.fullmatch(r"\d+\.\d{2}0", s) for s in decs)
        and all(len(s) >= 2 and s.endswith("0") for s in plain)
    )
    if not is_bugged:
        return ngow_lines
    return [
        f"{m.group(1)}{m.group(2).strip()[:-1]}" if (m := K_PLAIN_DMG_RE.match(ln)) else ln
        for ln in ngow_lines
    ]


def log_digest(ngow_lines: list[str]) -> str:
    norm = _normalize_ngow_lines_for_digest(ngow_lines)
    return hashlib.sha1("\n".join(norm).encode("utf-8")).hexdigest()


def load_existing_digests() -> set[str]:
    digests: set[str] = set()
    if not RAW_DIR.exists():
        return digests
    for path in RAW_DIR.glob("*.txt"):
        try:
            lines = extract_ngow_lines(path.read_text(encoding="utf-8", errors="ignore"))
            if is_valid_match_log(lines):
                digests.add(log_digest(lines))
        except OSError:
            pass
    return digests


def _run_git(args: list[str]) -> str:
    try:
        res = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return res.stdout.strip() if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def get_workspace_build_info() -> dict[str, Any]:
    app_bytes = APP_OW.read_bytes() if APP_OW.exists() else b""
    app_sha = hashlib.sha256(app_bytes).hexdigest() if app_bytes else ""
    head_sha = _run_git(["rev-parse", "--short", "HEAD"]) or "unknown"
    is_dirty = bool(_run_git(["status", "--porcelain", "--", "projects/NGOW/app.ow"]))

    info: dict[str, Any] = {
        "commit": head_sha,
        "dirty": is_dirty,
        "app_sha": app_sha[:8] if app_sha else "",
    }
    if is_dirty and app_sha:
        diff_text = _run_git(["diff", "HEAD", "--", "projects/NGOW/app.ow"])
        if diff_text:
            SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
            patch_name = f"{app_sha[:8]}.patch"
            patch_path = SNAPSHOTS_DIR / patch_name
            if not patch_path.exists():
                patch_path.write_text(diff_text + "\n", encoding="utf-8")
            info["patch"] = f"snapshots/{patch_name}"
    return info


def next_log_stem(map_name: str | None, now: datetime) -> str:
    safe_map = INVALID_FILENAME_RE.sub("_", (map_name or "未知地图").strip()).strip("_") or "未知地图"
    base = f"{now.strftime('%Y-%m-%d_%H%M')}_{safe_map}"
    stem = base
    idx = 2
    while (RAW_DIR / f"{stem}.txt").exists() or (PARSED_DIR / f"{stem}.json").exists():
        stem = f"{base}_{idx}"
        idx += 1
    return stem


def archive_match(
    raw_text: str,
    build_info: dict[str, Any] | None,
    seen_digests: set[str],
    now: datetime | None = None,
) -> tuple[Path, Path, dict[str, Any]] | None:
    ngow_lines = extract_ngow_lines(raw_text)
    if not is_valid_match_log(ngow_lines):
        return None

    digest = log_digest(ngow_lines)
    if digest in seen_digests:
        return None

    if build_info is None:
        build_info = get_workspace_build_info()

    now = now or datetime.now()
    m_map = MAP_RE.search(raw_text)
    map_name = m_map.group(1).strip() if m_map else None

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PARSED_DIR.mkdir(parents=True, exist_ok=True)
    stem = next_log_stem(map_name, now)
    raw_path = RAW_DIR / f"{stem}.txt"
    parsed_path = PARSED_DIR / f"{stem}.json"

    meta_parts = [
        f"time={now.isoformat(timespec='seconds')}",
        f"commit={build_info['commit']}",
        f"dirty={build_info['dirty']}",
    ]
    if build_info.get("app_sha"):
        meta_parts.append(f"app_sha={build_info['app_sha']}")
    if build_info.get("patch"):
        meta_parts.append(f"patch={build_info['patch']}")

    content = f"# META | {' | '.join(meta_parts)}\n{raw_text.rstrip()}\n"
    parsed = parse_log(content)

    raw_path.write_text(content, encoding="utf-8")
    parsed_path.write_text(json.dumps(parsed, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    seen_digests.add(digest)
    return raw_path, parsed_path, parsed


def backfill_parsed(overwrite: bool = False) -> tuple[int, int]:
    if not RAW_DIR.exists():
        return (0, 0)
    PARSED_DIR.mkdir(parents=True, exist_ok=True)
    created, skipped = 0, 0
    for raw_path in sorted(RAW_DIR.glob("*.txt")):
        parsed_path = PARSED_DIR / f"{raw_path.stem}.json"
        if parsed_path.exists() and not overwrite:
            skipped += 1
            continue
        parsed = parse_log(raw_path.read_text(encoding="utf-8", errors="ignore"))
        parsed_path.write_text(json.dumps(parsed, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        created += 1
    return (created, skipped)


def _wait_file_stable(path: Path, wait_sec: float = 0.5) -> bool:
    try:
        size1 = path.stat().st_size
    except OSError:
        return False
    if size1 <= 0:
        return False
    time.sleep(wait_sec)
    try:
        return path.stat().st_size == size1
    except OSError:
        return False


def snapshot_existing_files(watch_dir: Path) -> dict[Path, tuple[int, int]]:
    """记录启动时目录内已存在的日志文件签名，监听模式下不再回补这些历史文件。"""
    existing: dict[Path, tuple[int, int]] = {}
    if not watch_dir.is_dir():
        return existing
    for path in watch_dir.glob("*.txt"):
        try:
            st = path.stat()
        except OSError:
            continue
        existing[path] = (st.st_size, st.st_mtime_ns)
    return existing


def scan_directory(
    watch_dir: Path,
    seen_digests: set[str],
    seen_files: dict[Path, tuple[int, int]],
    quiet: bool,
    wait_stable: bool,
) -> int:
    if not watch_dir.is_dir():
        return 0
    archived = 0
    for path in sorted(watch_dir.glob("*.txt"), key=lambda p: p.stat().st_mtime):
        try:
            st = path.stat()
        except OSError:
            continue
        sig = (st.st_size, st.st_mtime_ns)
        if seen_files.get(path) == sig:
            continue
        if wait_stable and not _wait_file_stable(path):
            continue
        try:
            st = path.stat()
            sig = (st.st_size, st.st_mtime_ns)
            raw_text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        seen_files[path] = sig

        res = archive_match(
            raw_text,
            None,
            seen_digests,
            now=datetime.fromtimestamp(st.st_mtime),
        )
        if res is not None:
            raw_path, _parsed_path, parsed = res
            archived += 1
            if not quiet:
                beep_success()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 已归档 ({path.name}) -> {raw_path.stem} (.txt/.json)")
            print(format_summary(parsed))
            print("-" * 50)
    return archived


def main() -> int:
    ap = argparse.ArgumentParser(description="NGOW 对局日志文件自动归档器（raw/.txt + parsed/.json）")
    ap.add_argument("--watch-dir", type=Path, help="指定 OW Workshop 日志目录（默认自动检测 Documents/Overwatch/Workshop）")
    ap.add_argument("--interval", type=float, default=2.0, help="目录轮询间隔秒数（默认 2.0s）")
    ap.add_argument("--quiet", action="store_true", help="采集成功时不播放提示音")
    ap.add_argument("--scan", action="store_true", help="一次性扫描目录归档全部未收录日志并退出")
    ap.add_argument("--once", help="一次性归档指定文件（传 '-' 读 stdin）并退出")
    ap.add_argument("--backfill", action="store_true", help="将 raw/*.txt 批量补齐解析为 parsed/*.json 并退出")
    ap.add_argument("--overwrite", action="store_true", help="配合 --backfill 强制重解析已有 parsed/*.json")
    args = ap.parse_args()

    if args.backfill:
        created, skipped = backfill_parsed(overwrite=args.overwrite)
        print(f"历史日志回填完成: 写入 {created} 份，跳过 {skipped} 份。")
        return 0

    seen_digests = load_existing_digests()

    if args.once:
        if args.once == "-":
            raw = sys.stdin.read()
            mtime = None
        else:
            p = Path(args.once)
            raw = p.read_text(encoding="utf-8")
            mtime = datetime.fromtimestamp(p.stat().st_mtime)
        res = archive_match(raw, None, seen_digests, now=mtime)
        if res is None:
            print("未检测到有效的 [NGOW] 对局日志，或该日志已归档过（去重跳过）。")
            return 1
        raw_path, parsed_path, parsed = res
        print(format_summary(parsed))
        print(f"\n已归档:\n  RAW:    {raw_path}\n  PARSED: {parsed_path}")
        return 0

    watch_dir = args.watch_dir or detect_workshop_log_dir()
    seen_files: dict[Path, tuple[int, int]] = {}

    if args.scan:
        n = scan_directory(watch_dir, seen_digests, seen_files, quiet=True, wait_stable=False)
        print(f"扫描完成 ({watch_dir}): 新归档 {n} 份，累计已有 {len(seen_digests)} 份。")
        return 0

    # 启动时仅记录当前已存在的旧文件签名，不回补历史日志（删掉的异常战报也不会被重新拉回）
    seen_files = snapshot_existing_files(watch_dir)

    build_info = get_workspace_build_info()
    print("=== NGOW 对局日志文件自动采集器运行中（raw/ + parsed/）===")
    print(f"监听目录: {watch_dir}")
    print(
        f"已有归档: {len(seen_digests)} 局 | 已忽略启动前旧文件: {len(seen_files)} 个 | "
        f"当前代码: commit={build_info['commit']} | dirty={build_info['dirty']}"
    )
    if not watch_dir.is_dir():
        print("[提示] 监听目录尚未创建，开启游戏内「启用地图工坊查看器日志文件」并打完一局后会自动生成。")
    print("仅采集运行期间新落盘的对局日志（如需补扫历史文件请用 --scan），按 Ctrl+C 退出。\n")

    try:
        while True:
            scan_directory(watch_dir, seen_digests, seen_files, quiet=args.quiet, wait_stable=True)
            time.sleep(max(0.5, args.interval))
    except KeyboardInterrupt:
        print("\n已停止对局日志监听。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
