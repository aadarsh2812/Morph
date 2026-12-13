"""Exercise the run controller without launching an EDA tool."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import run


class Controller(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="morph fixture ")
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.root = Path(temp.name).resolve()
        self.runs = self.root / "runs"
        self.fail = False
        patches = [
            patch.object(run, "ROOT", self.root),
            patch.object(run, "RUNS", self.runs),
            patch.object(run, "command", return_value=""),
            patch.object(run, "context", return_value={"inputs": {"rtl": "fixture"}}),
            patch.object(run, "script", side_effect=lambda name: self.root / (name + ".sh")),
            patch.object(run, "report"),
            patch.object(run.subprocess, "run", side_effect=self.simulate),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def simulate(self, args, **kwargs):
        folder = Path(kwargs["env"]["RUN_DIR"]) / "syn"
        folder.mkdir(exist_ok=True)
        (folder / Path(args[-1]).stem).write_text("fixture")
        return run.subprocess.CompletedProcess(args, 7 if self.fail else 0)

    def invoke(self, action, **env):
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["run.py", action]):
            run.main()

    def test_isolation(self):
        self.invoke("syn")
        first = run.selected("")
        self.invoke("run", FROM="syn", TO="syn", BASE=first.name)
        second = run.selected("")
        self.assertNotEqual(first, second)
        self.assertEqual(run.load(second)["base"], first.name)
        (first / "syn/01_synthesis").write_text("changed")
        with self.assertRaises(SystemExit):
            self.invoke("run", FROM="gls", TO="gls", BASE=first.name)

    def test_failure_resume(self):
        self.fail = True
        with self.assertRaisesRegex(SystemExit, "7"):
            self.invoke("rtl")
        path = run.selected("")
        self.assertEqual(run.load(path)["status"], "FAIL")
        self.fail = False
        self.invoke("resume", RUN=path.name)
        self.assertEqual(run.load(path)["status"], "PASS")

    def test_protection(self):
        for name in ("", "latest", "..", "../releases", "/tmp", "legacy_unversioned"):
            with self.assertRaises(SystemExit):
                self.invoke("clean", RUN=name)
        self.invoke("rtl")
        path = run.selected("")
        with self.assertRaises(SystemExit):
            self.invoke("release", RUN=path.name, RELEASE_ID=run.PROTECTED)
        with self.assertRaises(SystemExit):
            self.invoke("release", RUN=path.name, RELEASE_ID="new")
        self.invoke("clean", RUN=path.name)
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
