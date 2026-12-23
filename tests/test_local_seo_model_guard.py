"""Live model calls cannot be enabled through legacy CLI or workflow inputs."""
import ast
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "zeus-independent-ai-seo.py"
WORKFLOW = ROOT / ".github" / "workflows" / "zeus-independent-ai-seo.yml"

class LocalSeoModelGuardTest(unittest.TestCase):
    def test_legacy_live_providers_refuse_before_api_even_if_yes(self):
        for provider in ("gemini", "alice", "both"):
            for approved in ("yes", "no"):
                with self.subTest(provider=provider, approved=approved):
                    proc = subprocess.run(
                        [sys.executable, str(SCRIPT), "--provider", provider, "--approved", approved],
                        cwd=ROOT, capture_output=True, text=True, timeout=5,
                    )
                    self.assertEqual(proc.returncode, 2)
                    self.assertIn("LIVE API DISABLED", proc.stderr)

    def test_local_dry_run_remains_working(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), "--provider", "dry-run", "--approved", "no"],
                              cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("DRY RUN: внешние API НЕ ВЫЗВАНЫ", proc.stdout)

    def test_no_network_endpoint_or_credentials_in_script_or_workflow(self):
        source=SCRIPT.read_text(encoding="utf-8")
        workflow=WORKFLOW.read_text(encoding="utf-8")
        for marker in ("generativelanguage.googleapis.com", "ai.api.cloud.yandex.net", "urllib.request",
                       "urlopen(", "GEMINI_API_KEY", "YANDEX_AI_API_KEY", "YANDEX_AI_FOLDER_ID"):
            self.assertNotIn(marker, source)
            self.assertNotIn(marker, workflow)
        imports = {node.names[0].name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Import)}
        self.assertFalse(any(x.startswith(("urllib", "requests", "http", "socket")) for x in imports))
        self.assertNotIn("secrets.", workflow)

if __name__ == "__main__":
    unittest.main()
