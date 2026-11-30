#!/usr/bin/env python3
"""Fail when analyzer docs validation reports errors.

Known static false positives are warnings; they are printed but do not fail
the gate.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    candidate = Path(sys.executable).with_name("qgis-analyzer")
    analyzer = str(candidate) if candidate.is_file() else shutil.which("qgis-analyzer")
    if analyzer is None:
        print("qgis-analyzer is not installed", file=sys.stderr)
        return 2
    result = subprocess.run(
        [analyzer, "docs", "validate", "src/qgis_manager", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        print(result.stdout, file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        return 2
    summary = payload["summary"]
    print(
        f"docstrings: {summary['errors']} errors, "
        f"{summary['warnings']} warnings across {summary['files']} files"
    )
    for finding in payload.get("findings", []):
        if finding.get("severity") == "warning":
            print(f"warning: {finding['file']}:{finding['line']} {finding['message']}")
    return 1 if summary["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
