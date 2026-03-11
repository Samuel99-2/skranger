"""Compatibility wrapper for legacy build commands.

Use: python build_ext.py build_ext --inplace --force
"""

from __future__ import annotations

import subprocess
import sys


if __name__ == "__main__":
    raise SystemExit(subprocess.call([sys.executable, "setup.py", *sys.argv[1:]]))