#!/usr/bin/env python3

# Compatibility wrapper around src.readme.

import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from src.readme import main  # noqa: E402


if __name__ == "__main__":
    main()
