"""Tests for init.py: `factory init` writes a project's first files and replaces none. Run with:
python3 -m unittest discover -s factory/tests
"""
import contextlib
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE))]

from factory import cli  # noqa: E402
from factory.common import git, guardrails  # noqa: E402

CONFIG = ".factory/guardrails.json"


class InitTest(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="factory-init-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        git(self.root, "config", "user.name", "T")
        git(self.root, "config", "user.email", "t@example.org")
        git(self.root, "config", "commit.gpgsign", "false")

    def write(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), encoding="utf-8") as handle:
            return handle.read()

    def init(self, *args, answers="", cwd=None):
        out, err = io.TextIOWrapper(io.BytesIO(), write_through=True, newline="\n"), io.StringIO()
        before = os.getcwd()
        os.chdir(cwd or self.root)
        try:
            with mock.patch("sys.stdin", io.StringIO(answers)), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = cli.main(["init", *args])
        finally:
            os.chdir(before)
        self.out, self.err = out.buffer.getvalue().decode(), err.getvalue()
        return code

    def test_the_answers_are_written_and_the_config_loads(self):
        self.assertEqual(self.init(answers='run "all tests"\ntests/** **/*_test.py\n'), 0, self.err)
        self.assertEqual(json.loads(self.read(CONFIG)), {
            "version": 1, "checks": [{"id": "tests", "run": 'run "all tests"'}], "testPaths": ["tests/**", "**/*_test.py"]})
        self.assertEqual(self.read(".gitignore"), ".claude/workflow/\n")
        self.assertIn(f"  git add {CONFIG} .gitignore\n  git commit -m 'Set up the factory'\n", self.out)
        git(self.root, "add", CONFIG, ".gitignore")
        git(self.root, "commit", "-q", "-m", "x")
        self.assertEqual(guardrails.load_config(self.root, "HEAD")["testPaths"], ["tests/**", "**/*_test.py"])

    def test_empty_answers_and_options(self):
        self.assertEqual(self.init(answers="\n"), 0, self.err)
        self.assertEqual(json.loads(self.read(CONFIG)), {"version": 1, "checks": []})
        os.remove(os.path.join(self.root, CONFIG))
        self.assertEqual(self.init("--test", "make test", "--test-paths", "a/**", "--test-paths", "b/**"), 0, self.err)
        self.assertEqual(json.loads(self.read(CONFIG)), {
            "version": 1, "checks": [{"id": "tests", "run": "make test"}], "testPaths": ["a/**", "b/**"]})
        os.remove(os.path.join(self.root, CONFIG))
        self.assertEqual(self.init("--test", "make test"), 0, self.err)
        self.assertNotIn("testPaths", json.loads(self.read(CONFIG)))
        self.assertIn("Without testPaths", self.out)

    def test_nothing_is_replaced(self):
        self.write(CONFIG, "mine")
        self.write(".gitignore", "*.log")
        self.assertEqual(self.init(), 0, self.err)
        self.assertEqual((self.read(CONFIG), self.read(".gitignore")), ("mine", "*.log\n.claude/workflow/\n"))
        self.assertIn("  git add .gitignore\n", self.out)
        self.assertEqual(self.init(), 0, self.err)
        self.assertEqual(self.read(".gitignore"), "*.log\n.claude/workflow/\n")
        self.assertIn("Nothing to do", self.out)

    def test_without_an_answer_nothing_is_written(self):
        for answers in ("", "make test\n"):
            self.assertEqual(self.init(answers=answers), 2)
            self.assertIn("--test <command>", self.err)
            self.assertEqual(git(self.root, "status", "--porcelain").stdout, "")

    def test_a_subfolder_a_workspace_and_no_repo(self):
        folder = os.path.join(self.root, "sub")
        os.mkdir(folder)
        self.assertEqual(self.init("--test", "", cwd=folder), 0, self.err)
        self.assertTrue(os.path.isfile(os.path.join(self.root, CONFIG)))
        self.assertIn(shlex_line(self.root), self.out)
        self.write(".factory/repos.json", '{"version": 1, "repos": {}}')
        self.assertEqual(self.init("--test", ""), 2)
        self.assertIn("is a workspace", self.err)
        with tempfile.TemporaryDirectory() as outside:
            self.assertEqual(self.init("--test", "", cwd=outside), 2)
            self.assertIn("is not in a git repository", self.err)


def shlex_line(root):
    """In a subfolder `git add <path from the root>` would fail, so the folder is named."""
    return "  " + shlex.join(["git", "-C", root, "add", CONFIG, ".gitignore"]) + "\n"


if __name__ == "__main__":
    unittest.main()
