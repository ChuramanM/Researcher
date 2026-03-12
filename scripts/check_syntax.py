"""Helper that compiles key modules to catch syntax errors."""

from __future__ import annotations

import py_compile
import sys
from pathlib import Path


FILES_TO_CHECK = [
    Path("streamlit_app/app.py"),
    Path("streamlit_app/services/research_service.py"),
    Path("research_agent.py"),
]


def main() -> int:
    errors = []
    for path in FILES_TO_CHECK:
        absolute = path.resolve()
        if not absolute.exists():
            errors.append(f"{path} not found")
            continue
        try:
            py_compile.compile(str(absolute), doraise=True)
            print(f"Compiled {path}")
        except py_compile.PyCompileError as exc:
            errors.append(str(exc))
    if not errors:
        print("Syntax check passed for all targets.")
        return 0
    print("\n".join(errors), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
