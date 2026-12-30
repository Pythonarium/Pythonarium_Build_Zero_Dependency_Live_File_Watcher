#!/usr/bin/env python3
"""Safe Demo Sandbox & Live Edit Simulator for file_watcher.py.

Usage:
    python3 demo_project.py             # Create Demo_App/ sandbox
    python3 demo_project.py --simulate  # Create sandbox and trigger live edits
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

DEMO_DIR = Path("Demo_App")

APP_V1 = '''"""Tiny sample module watched by file_watcher.py."""


def add_tax(price: float, rate: float = 0.10) -> float:
    return round(price * (1 + rate), 2)
'''

APP_BUGGY = '''"""Tiny sample module watched by file_watcher.py."""


def add_tax(price: float, rate: float = 0.10) -> float:
    return round(price + rate, 2)  # Bug: added rate instead of multiplying!
'''

TEST_APP = '''"""Zero-dependency test script for Demo_App."""

from app import add_tax


def run_tests() -> None:
    result = add_tax(100.0, 0.10)
    assert result == 110.0, f"Expected 110.0, got {result}"
    print("OK: test_add_tax -> 110.00")


if __name__ == "__main__":
    run_tests()
'''

HELPER_CODE = '''"""Sample new helper module."""


def shout(text: str) -> str:
    return text.upper()
'''


def setup_sandbox() -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    (DEMO_DIR / "app.py").write_text(APP_V1, encoding="utf-8")
    (DEMO_DIR / "test_app.py").write_text(TEST_APP, encoding="utf-8")
    print(f"Created safe demo folder: {DEMO_DIR.resolve()}")
    for item in sorted(DEMO_DIR.glob("*.py")):
        print(f"  - {item.name} ({item.stat().st_size} bytes)")


def simulate_edits() -> None:
    setup_sandbox()
    watcher_cmd = [
        sys.executable,
        "file_watcher.py",
        str(DEMO_DIR),
        "--ext",
        ".py",
        "--interval",
        "0.3",
        "--debounce",
        "0.2",
        "--cmd",
        f"{sys.executable} {DEMO_DIR / 'test_app.py'}",
    ]
    print("\nStarting live watcher simulation...\n", flush=True)
    proc = subprocess.Popen(watcher_cmd)
    try:
        time.sleep(0.8)
        # 1) Introduce a bug in app.py
        (DEMO_DIR / "app.py").write_text(APP_BUGGY, encoding="utf-8")
        time.sleep(1.0)
        # 2) Fix the bug in app.py
        (DEMO_DIR / "app.py").write_text(APP_V1, encoding="utf-8")
        time.sleep(1.0)
        # 3) Add a new file
        helper = DEMO_DIR / "helpers.py"
        helper.write_text(HELPER_CODE, encoding="utf-8")
        time.sleep(1.0)
        # 4) Delete the helper file
        helper.unlink()
        time.sleep(0.8)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("\nWatcher stopped cleanly. Simulation complete!", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Set up or simulate Demo_App for file_watcher.py")
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Run file_watcher.py and trigger realistic edits automatically",
    )
    args = parser.parse_args()
    if args.simulate:
        simulate_edits()
    else:
        setup_sandbox()


if __name__ == "__main__":
    main()
