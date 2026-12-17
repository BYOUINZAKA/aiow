#!/usr/bin/env python3
"""NGOW 对局日志全自动后台采集归档器（Windows 事件驱动版）。

零交互、零轮询（0% 空载 CPU），同步归档原始日志（raw/*.txt）与解析结构（parsed/*.json）：
- 通过 Win32 AddClipboardFormatListener 注册内核级剪贴板事件（WM_CLIPBOARDUPDATE），
  平时完全休眠于 GetMessageW，仅在剪贴板变化瞬间唤醒；
- 仅当「Overwatch.exe 在前台」且「剪贴板内容符合 [NGOW] 日志格式」时触发采集；
- 按 [NGOW] 行内容 SHA-1 去重，保留原始文本并首行附带 # META 代码版本标记，同时写入解析后的 .json；
- 若 app.ow 存在未提交改动，自动在 snapshots/ 保存 .patch 快照（按哈希去重）；
- 采集成功播放提示音，无需切出游戏即可确认。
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
from ctypes import wintypes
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

CF_UNICODETEXT = 13
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_CLIPBOARDUPDATE = 0x031D

if sys.platform == "win32":
    import winsound

    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32

    WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    PHANDLER_ROUTINE = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.UINT),
            ("style", wintypes.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HANDLE),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HANDLE),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
            ("hIconSm", wintypes.HANDLE),
        ]

    _user32.GetForegroundWindow.argtypes = []
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.OpenClipboard.argtypes = [wintypes.HWND]
    _user32.OpenClipboard.restype = wintypes.BOOL
    _user32.CloseClipboard.argtypes = []
    _user32.CloseClipboard.restype = wintypes.BOOL
    _user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    _user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    _user32.GetClipboardData.argtypes = [wintypes.UINT]
    _user32.GetClipboardData.restype = wintypes.HANDLE
    _user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _user32.DefWindowProcW.restype = ctypes.c_ssize_t
    _user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    _user32.RegisterClassExW.restype = wintypes.ATOM
    _user32.CreateWindowExW.argtypes = [
        wintypes.DWORD,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HWND,
        wintypes.HMENU,
        wintypes.HINSTANCE,
        wintypes.LPVOID,
    ]
    _user32.CreateWindowExW.restype = wintypes.HWND
    _user32.DestroyWindow.argtypes = [wintypes.HWND]
    _user32.DestroyWindow.restype = wintypes.BOOL
    _user32.AddClipboardFormatListener.argtypes = [wintypes.HWND]
    _user32.AddClipboardFormatListener.restype = wintypes.BOOL
    _user32.RemoveClipboardFormatListener.argtypes = [wintypes.HWND]
    _user32.RemoveClipboardFormatListener.restype = wintypes.BOOL
    _user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    _user32.GetMessageW.restype = ctypes.c_int
    _user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    _user32.TranslateMessage.restype = wintypes.BOOL
    _user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    _user32.DispatchMessageW.restype = ctypes.c_ssize_t
    _user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _user32.PostMessageW.restype = wintypes.BOOL
    _user32.PostQuitMessage.argtypes = [ctypes.c_int]
    _user32.PostQuitMessage.restype = None

    _kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    _kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    _kernel32.SetConsoleCtrlHandler.argtypes = [PHANDLER_ROUTINE, wintypes.BOOL]
    _kernel32.SetConsoleCtrlHandler.restype = wintypes.BOOL
    _kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL
    _kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    _kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    _kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalLock.restype = ctypes.c_void_p
    _kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    _kernel32.GlobalUnlock.restype = wintypes.BOOL


def get_foreground_exe_name() -> str:
    if sys.platform != "win32":
        return ""
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return ""
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ""
    hproc = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not hproc:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(512)
        size = wintypes.DWORD(512)
        if _kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
            return Path(buf.value).name.lower()
        return ""
    finally:
        _kernel32.CloseHandle(hproc)


def read_clipboard_text(retries: int = 4, delay: float = 0.08) -> str | None:
    if sys.platform != "win32":
        return None
    if not _user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return None
    for _ in range(retries):
        if _user32.OpenClipboard(None):
            try:
                handle = _user32.GetClipboardData(CF_UNICODETEXT)
                if not handle:
                    return None
                ptr = _kernel32.GlobalLock(handle)
                if not ptr:
                    return None
                try:
                    return ctypes.wstring_at(ptr)
                finally:
                    _kernel32.GlobalUnlock(handle)
            finally:
                _user32.CloseClipboard()
        time.sleep(delay)
    return None


def beep_success() -> None:
    if sys.platform == "win32":
        try:
            winsound.Beep(880, 110)
            winsound.Beep(1175, 160)
        except RuntimeError:
            pass


def beep_duplicate() -> None:
    if sys.platform == "win32":
        try:
            winsound.Beep(520, 120)
        except RuntimeError:
            pass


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


def log_digest(ngow_lines: list[str]) -> str:
    return hashlib.sha1("\n".join(ngow_lines).encode("utf-8")).hexdigest()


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
            ["git", *args],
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
    build_info: dict[str, Any],
    seen_digests: set[str],
    now: datetime | None = None,
) -> tuple[Path, Path, dict[str, Any]] | None:
    ngow_lines = extract_ngow_lines(raw_text)
    if not is_valid_match_log(ngow_lines):
        return None

    digest = log_digest(ngow_lines)
    if digest in seen_digests:
        return None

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


def run_event_watcher(target_exe: str, any_window: bool, quiet: bool, seen_digests: set[str]) -> int:
    def on_clipboard_update() -> None:
        if not any_window and get_foreground_exe_name() != target_exe:
            return
        time.sleep(0.08)
        text = read_clipboard_text()
        if not text:
            return
        ngow_lines = extract_ngow_lines(text)
        if not is_valid_match_log(ngow_lines):
            return
        digest = log_digest(ngow_lines)
        if digest in seen_digests:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 检测到重复日志，已跳过。")
            if not quiet:
                beep_duplicate()
            return
        res = archive_match(text, get_workspace_build_info(), seen_digests)
        if res is not None:
            raw_path, _parsed_path, parsed = res
            if not quiet:
                beep_success()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 已归档 -> {raw_path.stem} (.txt/.json)")
            print(format_summary(parsed))
            print("-" * 50)

    def wndproc(hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_CLIPBOARDUPDATE:
            try:
                on_clipboard_update()
            except Exception as exc:  # noqa: BLE001
                print(f"[警告] 处理剪贴板更新失败: {exc}", file=sys.stderr)
            return 0
        if msg == WM_CLOSE:
            _user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            _user32.PostQuitMessage(0)
            return 0
        return _user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    wndproc_cb = WNDPROC(wndproc)
    hinst = _kernel32.GetModuleHandleW(None)
    class_name = "NGOWMatchLogWatcherWindow"

    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = wndproc_cb
    wc.hInstance = hinst
    wc.lpszClassName = class_name
    _user32.RegisterClassExW(ctypes.byref(wc))

    hwnd_message = wintypes.HWND(-3)
    hwnd = _user32.CreateWindowExW(0, class_name, class_name, 0, 0, 0, 0, 0, hwnd_message, None, hinst, None)
    if not hwnd:
        print("创建后台监听窗口失败。", file=sys.stderr)
        return 1

    if not _user32.AddClipboardFormatListener(hwnd):
        _user32.DestroyWindow(hwnd)
        print("注册系统剪贴板监听失败。", file=sys.stderr)
        return 1

    def on_ctrl_break(_ctrl_type: int) -> bool:
        _user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        return True

    ctrl_cb = PHANDLER_ROUTINE(on_ctrl_break)
    _kernel32.SetConsoleCtrlHandler(ctrl_cb, True)

    try:
        msg = wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        _kernel32.SetConsoleCtrlHandler(ctrl_cb, False)
        _user32.RemoveClipboardFormatListener(hwnd)
        if _user32.IsWindow(hwnd):
            _user32.DestroyWindow(hwnd)

    print("\n已停止对局日志监听。")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="NGOW 对局日志全自动事件驱动归档（raw/.txt + parsed/.json）")
    ap.add_argument("--any-window", action="store_true", help="不限制前台必须为 Overwatch.exe（调试用）")
    ap.add_argument("--process", default="overwatch.exe", help="前台进程名过滤（默认 overwatch.exe）")
    ap.add_argument("--quiet", action="store_true", help="采集成功时不播放提示音")
    ap.add_argument("--once", help="一次性归档指定文件（传 '-' 读 stdin，传 'clip' 读剪贴板）并退出")
    ap.add_argument("--backfill", action="store_true", help="将 raw/*.txt 批量补齐解析为 parsed/*.json 并退出")
    args = ap.parse_args()

    if args.backfill:
        created, skipped = backfill_parsed(overwrite=False)
        print(f"历史日志回填完成: 新建 {created} 份，已存在跳过 {skipped} 份。")
        return 0

    seen_digests = load_existing_digests()

    if args.once:
        if args.once == "-":
            raw = sys.stdin.read()
        elif args.once.lower() == "clip":
            raw = read_clipboard_text() or ""
        else:
            raw = Path(args.once).read_text(encoding="utf-8")

        res = archive_match(raw, get_workspace_build_info(), seen_digests)
        if res is None:
            print("未检测到有效的 [NGOW] 对局日志，或该日志已归档过（去重跳过）。")
            return 1
        raw_path, parsed_path, parsed = res
        print(format_summary(parsed))
        print(f"\n已归档:\n  RAW:    {raw_path}\n  PARSED: {parsed_path}")
        return 0

    if sys.platform != "win32":
        print("事件驱动后台监听仅支持 Windows；其余平台请使用 --once。", file=sys.stderr)
        return 2

    build_info = get_workspace_build_info()
    print("=== NGOW 对局日志自动采集器运行中（事件驱动惰性监听 · raw/ + parsed/）===")
    print(f"前台过滤: {'任意窗口' if args.any_window else args.process.lower()} | 已有历史归档: {len(seen_digests)} 局")
    print(f"当前代码: commit={build_info['commit']} | dirty={build_info['dirty']}")
    print("进入游戏打完后，在查看器点「复制」即可自动保存至 raw/ 与 parsed/ 并响铃提示，按 Ctrl+C 退出。\n")

    return run_event_watcher(args.process.lower(), args.any_window, args.quiet, seen_digests)


if __name__ == "__main__":
    raise SystemExit(main())
