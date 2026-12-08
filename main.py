#!/usr/bin/env python3
"""LucidFocus entry point (also used by PyInstaller)."""
import sys


def _print(text: str) -> None:
    if sys.stdout is None:
        return
    try:
        print(text, flush=True)
    except Exception:
        pass


def _entry() -> int:
    if "--selftest" in sys.argv:
        index = sys.argv.index("--selftest")
        if index + 1 >= len(sys.argv):
            _print("usage: LucidFocus --selftest IMAGE [--out JSON]")
            return 64
        out_path = None
        if "--out" in sys.argv and sys.argv.index("--out") + 1 < len(sys.argv):
            out_path = sys.argv[sys.argv.index("--out") + 1]
        from lucidfocus.selftest import run
        return run(sys.argv[index + 1], out_path)
    if "--version" in sys.argv:
        from lucidfocus import __version__
        _print(f"LucidFocus {__version__}")
        return 0
    from lucidfocus.app import main
    return main()


if __name__ == "__main__":
    raise SystemExit(_entry())
