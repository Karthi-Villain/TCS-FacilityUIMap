"""Standalone CLI wrapper to extract static category/sub-type JSON & CSV."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.services.extractor import run_static_extraction


def main() -> None:
    settings = get_settings()
    summary = run_static_extraction(settings, write_files=True)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
