import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
QB = REPO_ROOT / "question-tracker" / "qb"
KLOUD_DIR = REPO_ROOT / "UwU_KlOuD_Storage-AsAnIndependentTool"
KLOUD = KLOUD_DIR / "kloud"


def load_script_module(name: str, path: Path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class TestQuestionTracker(unittest.TestCase):
    def test_qb_end_to_end_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env = os.environ.copy()
            env["QUESTBOX_DB"] = str(Path(tmpdir) / "test.db")

            def run_qb(*args):
                return subprocess.run(
                    [sys.executable, str(QB), *args],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )

            r_init = run_qb("init")
            self.assertIn("Initialized", r_init.stdout)

            r_q1 = run_qb("add", "How does SQLite FTS5 rank BM25?", "-c", "databases", "-t", "sqlite,fts5", "-e", "4")
            self.assertIn("#1 filed.", r_q1.stdout)

            r_q2 = run_qb("add", "Can external content FTS5 stay synced via triggers?", "-c", "databases", "-t", "sqlite,triggers", "-p", "1", "-e", "5")
            self.assertIn("#2 filed.", r_q2.stdout)

            r_ans = run_qb("answer", "1", "BM25 scores term frequency and inverse document frequency.")
            self.assertIn("#1 marked answered.", r_ans.stdout)

            r_search = run_qb("search", "BM25")
            self.assertIn("SQLite FTS5", r_search.stdout)

            r_chain = run_qb("chain", "2")
            self.assertIn("#1 [answered]", r_chain.stdout)
            self.assertIn("  #2 [open]", r_chain.stdout)

            r_stats = run_qb("stats")
            self.assertIn("questbox stats (2 questions total)", r_stats.stdout)
            self.assertIn("databases", r_stats.stdout)

            # Cycle prevention on link
            r_self = subprocess.run(
                [sys.executable, str(QB), "link", "1", "1"],
                env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(r_self.returncode, 0)
            self.assertIn("Cannot link a question to itself", r_self.stderr)

            r_cycle = subprocess.run(
                [sys.executable, str(QB), "link", "1", "2"],
                env=env, capture_output=True, text=True,
            )
            self.assertNotEqual(r_cycle.returncode, 0)
            self.assertIn("would create a cycle", r_cycle.stderr)


class TestKloudCLIAndSecurity(unittest.TestCase):
    def test_all_cli_help_flags(self):
        scripts = [
            QB,
            KLOUD,
            KLOUD_DIR / "kloud-vpn",
            KLOUD_DIR / "kloud-sync",
            KLOUD_DIR / "kloud-schedule",
        ]
        for script in scripts:
            with self.subTest(script=script.name):
                res = subprocess.run(
                    [sys.executable, str(script), "--help"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertIn("usage:", res.stdout.lower())

    def test_kloud_security_hardening(self):
        source = KLOUD.read_text(encoding="utf-8")
        self.assertIn("Content-Security-Policy", source)
        self.assertIn("X-Content-Type-Options", source)
        self.assertIn("X-Frame-Options", source)

        kloud_mod = load_script_module("kloud_mod", KLOUD)
        self.assertNotIn("innerHTML", kloud_mod.INDEX_HTML)
        self.assertNotIn("onclick=", kloud_mod.INDEX_HTML)
        handler = object.__new__(kloud_mod.Handler)
        handler.cfg = {"root": "/tmp/kloud-test-root"}

        self.assertIsNone(handler._safe_path("../etc/passwd"))
        self.assertIsNone(handler._safe_path("sub/file.txt"))
        self.assertIsNone(handler._safe_path("sub\\file.txt"))
        self.assertIsNone(handler._safe_path("bad\x00name"))
        self.assertIsNone(handler._safe_path(".."))
        self.assertEqual(handler._safe_path("notes.txt"), Path("/tmp/kloud-test-root/notes.txt"))

        digest = kloud_mod.hash_token("example-token", "00112233445566778899aabbccddeeff")
        self.assertEqual(len(digest), 64)

        res = subprocess.run(
            [sys.executable, str(KLOUD), "serve", "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("127.0.0.1", res.stdout)

        r_vpn = subprocess.run(
            [sys.executable, str(KLOUD_DIR / "kloud-vpn"), "init", "--name", "../../evil", "--address", "10.66.0.1/24"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r_vpn.returncode, 0)
        self.assertIn("Invalid machine name", r_vpn.stderr)

        r_sched = subprocess.run(
            [sys.executable, str(KLOUD_DIR / "kloud-schedule"), "install", "--interval-minutes", "0"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(r_sched.returncode, 0)
        self.assertIn("interval-minutes must be between 1 and 59", r_sched.stderr)


if __name__ == "__main__":
    unittest.main()
