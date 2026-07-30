from __future__ import annotations

import subprocess
import sys

def test_module_without_subcommand_prints_usage() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "patcher"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "usage:" in result.stdout.lower()
