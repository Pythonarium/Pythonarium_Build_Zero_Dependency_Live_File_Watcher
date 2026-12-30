#!/usr/bin/env python3
"""Zero-Dependency Live File Watcher (pure Python standard library).

Usage:
    python3 file_watcher.py Demo_App --ext .py --cmd "python3 Demo_App/test_app.py"
    python3 file_watcher.py . --ext .py .md --interval 0.5 --debounce 0.4 --cmd "echo Changed!"
"""

import argparse
import subprocess
import time
from pathlib import Path

IGNORE_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".pytest_cache"}


def snapshot_folder(root: Path, extensions: set[str]) -> dict[Path, int]:
    """Return a {relative_path: mtime_ns} snapshot of matching files."""
    state: dict[Path, int] = {}
    for item in root.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(root)
        if any(part in IGNORE_DIRS for part in rel.parts):
            continue
        if extensions and item.suffix.lower() not in extensions:
            continue
        try:
            state[rel] = item.stat().st_mtime_ns
        except FileNotFoundError:
            # File was removed between rglob() and stat().
            continue
    return state


def diff_snapshots(
    previous: dict[Path, int], current: dict[Path, int]
) -> tuple[list[Path], list[Path], list[Path]]:
    """Compare two snapshots and return (created, modified, deleted) paths."""
    prev_keys = previous.keys()
    curr_keys = current.keys()

    created = sorted(curr_keys - prev_keys)
    deleted = sorted(prev_keys - curr_keys)
    modified = sorted(
        path for path in (curr_keys & prev_keys) if current[path] != previous[path]
    )
    return created, modified, deleted


def run_command(cmd: str, cwd: Path) -> int:
    """Execute the configured shell command and return its exit code."""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] Running: {cmd}", flush=True)
    result = subprocess.run(cmd, shell=True, cwd=cwd)
    status = "PASSED" if result.returncode == 0 else f"FAILED (exit {result.returncode})"
    print(f"[{timestamp}] -> {status}\n", flush=True)
    return result.returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Watch a folder for changes and auto-run any command (pure Python)."
    )
    parser.add_argument(
        "folder",
        nargs="?",
        default=".",
        help="Folder to watch (default: current directory)",
    )
    parser.add_argument(
        "--ext",
        nargs="*",
        default=[".py"],
        help="File extensions to watch, e.g. --ext .py .txt (default: .py)",
    )
    parser.add_argument(
        "--cmd",
        required=True,
        help='Command to run on change, e.g. --cmd "python3 test_app.py"',
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.5,
        help="Polling interval in seconds (default: 0.5)",
    )
    parser.add_argument(
        "--debounce",
        type=float,
        default=0.4,
        help="Minimum cooldown between runs in seconds (default: 0.4)",
    )
    parser.add_argument(
        "--run-initial",
        action="store_true",
        help="Run the command once immediately on startup",
    )
    return parser


def normalize_extensions(raw_exts: list[str]) -> set[str]:
    cleaned: set[str] = set()
    for ext in raw_exts:
        token = ext.strip().lower()
        if not token:
            continue
        cleaned.add(token if token.startswith(".") else f".{token}")
    return cleaned


def watch_loop(
    root: Path,
    extensions: set[str],
    cmd: str,
    interval: float = 0.5,
    debounce: float = 0.4,
    run_initial: bool = False,
) -> None:
    """Poll the target folder and trigger cmd on debounced file changes."""
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"Error: folder not found -> {root}")

    ext_label = ", ".join(sorted(extensions)) if extensions else "all files"
    print(f"Watching: {root.resolve()}", flush=True)
    print(f"Filter:   {ext_label}  |  Interval: {interval}s  |  Debounce: {debounce}s", flush=True)
    print(f"Command:  {cmd}", flush=True)
    print("Press Ctrl+C to stop.\n", flush=True)

    previous = snapshot_folder(root, extensions)
    last_run = 0.0

    if run_initial:
        run_command(cmd, cwd=Path.cwd())
        last_run = time.monotonic()

    try:
        while True:
            time.sleep(interval)
            current = snapshot_folder(root, extensions)
            created, modified, deleted = diff_snapshots(previous, current)

            if created or modified or deleted:
                for path in created:
                    print(f"[CREATED]  {path}", flush=True)
                for path in modified:
                    print(f"[MODIFIED] {path}", flush=True)
                for path in deleted:
                    print(f"[DELETED]  {path}", flush=True)

                now = time.monotonic()
                if now - last_run >= debounce:
                    run_command(cmd, cwd=Path.cwd())
                    last_run = time.monotonic()
                else:
                    print("(debounced — waiting for cooldown)\n", flush=True)

                previous = current
    except KeyboardInterrupt:
        print("\nWatcher stopped cleanly. Goodbye!", flush=True)


def main() -> None:
    args = build_parser().parse_args()
    root = Path(args.folder)
    extensions = normalize_extensions(args.ext)
    watch_loop(
        root=root,
        extensions=extensions,
        cmd=args.cmd,
        interval=args.interval,
        debounce=args.debounce,
        run_initial=args.run_initial,
    )


if __name__ == "__main__":
    main()
