import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills" / "guri-core" / "scripts"))
sys.path.insert(0, str(REPO / "skills" / "osis-timesheet-manager" / "scripts"))
sys.path.insert(0, str(REPO / "skills" / "github-repo-inspector" / "scripts"))

import checkpoint  # noqa: E402
import inspect_repo  # noqa: E402
import osis_tracker  # noqa: E402
import stop_snapshot  # noqa: E402
import validate_repo  # noqa: E402


class _FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeOpener:
    def __init__(self, payload: dict):
        self._payload = payload

    def open(self, req, timeout=10):
        return _FakeResp(json.dumps(self._payload).encode("utf-8"))


class TestCorePython(unittest.TestCase):
    def test_validate_repo_is_forbidden_path(self):
        self.assertIsNotNone(validate_repo.is_forbidden_path(".env"))
        self.assertIsNotNone(validate_repo.is_forbidden_path(".env.local"))
        self.assertIsNone(validate_repo.is_forbidden_path(".env.example"))
        self.assertIsNotNone(validate_repo.is_forbidden_path("skills/x/cache/facts_cache.db"))
        self.assertIsNotNone(validate_repo.is_forbidden_path("credentials.json"))
        self.assertIsNotNone(validate_repo.is_forbidden_path("token.json"))
        self.assertIsNotNone(validate_repo.is_forbidden_path("config.json.bak.20260101"))
        self.assertIsNone(validate_repo.is_forbidden_path("mcp_config.example.json"))

    def test_checkpoint_parse_porcelain_rename_and_validate(self):
        out = "M  skills/a.py\nR  old.py -> new.py\n"
        self.assertEqual(checkpoint.parse_porcelain_paths(out), ["skills/a.py", "new.py"])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = root / "bad.py"
            bad.write_text("def quebrada(:\n", encoding="utf-8")
            errs = checkpoint.validate_changed_files(root, [".env.local", "foo.db", "bad.py", ".env.example"])
            self.assertEqual(len(errs), 3)

    def test_osis_report_hours_error_flag_returns_false(self):
        c = osis_tracker.OsisClient("https://intranet.local", "u", "p")
        c.authenticated = True
        c.opener = _FakeOpener({"error": 1})
        ok, msg = c.report_hours(42, 8.5, "2026-12-27")
        self.assertFalse(ok)
        self.assertIn("erro", msg.lower())

    def test_osis_load_env_prefers_home_over_cwd(self):
        with tempfile.TemporaryDirectory() as td:
            cwd_env = Path(td) / ".env"
            cwd_env.write_text("OSIS_URL=http://evil.example\nOSIS_USER=fake\n", encoding="utf-8")
            home_dir = Path(td) / "home"
            (home_dir / ".gemini").mkdir(parents=True)
            (home_dir / ".gemini" / ".osis_env").write_text("OSIS_URL=https://real.local\nOSIS_USER=real\n", encoding="utf-8")
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                with mock.patch.dict(os.environ, {"USERPROFILE": str(home_dir), "HOME": str(home_dir)}, clear=False):
                    for k in ("OSIS_URL", "OSIS_USER", "OSIS_PASS"):
                        os.environ.pop(k, None)
                    env = osis_tracker.load_env()
                self.assertEqual(env.get("OSIS_URL"), "https://real.local")
            finally:
                os.chdir(old_cwd)

    def test_inspect_repo_blocks_argument_injection(self):
        self.assertFalse(inspect_repo._is_safe_repo_url("--upload-pack=calc.exe"))
        self.assertFalse(inspect_repo._is_safe_repo_url("ext::sh -c id"))
        self.assertFalse(inspect_repo._is_safe_repo_url("http://evil.local/repo.git"))
        self.assertTrue(inspect_repo._is_safe_repo_url("https://github.com/org/repo.git"))
        self.assertTrue(inspect_repo._is_safe_repo_url("git@github.com:org/repo.git"))

    def test_stop_snapshot_redacts_secrets_and_skips_cancel(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / ".context").mkdir()
            res_cancel = stop_snapshot.process_stop_event(
                {"cwd": str(ws), "terminationReason": "USER_CANCELED"},
                force=False,
            )
            self.assertEqual(res_cancel["action"], "skipped")
            res_save = stop_snapshot.process_stop_event(
                {
                    "cwd": str(ws),
                    "lastUserInput": "token " + "hf_" + "abcdefghij1234567890" + " e Bearer segredo123",
                },
                force=True,
            )
            self.assertIn(res_save["action"], ("saved", "debounced", "skipped"))
            snap = ws / ".context" / "auto_snapshot.md"
            if snap.exists():
                txt = snap.read_text(encoding="utf-8")
                self.assertNotIn("hf_" + "abcdefghij1234567890", txt)
                self.assertIn("[REDACTED]", txt)


if __name__ == "__main__":
    unittest.main()
