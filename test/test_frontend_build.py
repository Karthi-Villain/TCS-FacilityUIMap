"""Frontend build & prefix configuration test (run with python)."""

from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


class TestFrontendBuild(unittest.TestCase):
    def test_build_with_uat_subpath_and_canvas_default(self) -> None:
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
        self.assertIsNotNone(npm_cmd, "npm must be installed")

        env = os.environ.copy()
        env["VITE_BASE_PATH"] = "/DataLake/Citizen/Community360"
        env["VITE_API_BASE_URL"] = "/DataLake/Citizen/Community360-api"
        env["VITE_DEFAULT_MAP_MODE"] = "canvas"

        proc = subprocess.run(
            [npm_cmd, "run", "build"],
            cwd=str(FRONTEND_DIR),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"Build failed:\n{proc.stdout}\n{proc.stderr}")

        index_html = (FRONTEND_DIR / "dist" / "index.html").read_text(encoding="utf-8")
        self.assertIn("/DataLake/Citizen/Community360/assets/", index_html)

        js_files = list((FRONTEND_DIR / "dist" / "assets").glob("*.js"))
        self.assertGreater(len(js_files), 0)
        bundle_text = js_files[0].read_text(encoding="utf-8")
        self.assertIn("/DataLake/Citizen/Community360-api", bundle_text)
        self.assertIn("Canvas (No OSM)", bundle_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
