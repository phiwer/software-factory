"""`factory init`: writes the files that a project needs before its first ticket. It asks, guesses nothing,
replaces nothing and commits nothing."""
import os
import shlex
import sys

from . import workspace
from .common import FactoryError, git, read_text, same_path, write_json, write_text

GUARDRAILS = ".factory/guardrails.json"
IGNORED = ".claude/workflow/"     # where the design and close sessions keep their notes


def run(root, test, test_paths):
    if workspace.is_workspace(root):
        raise FactoryError(f"{root} is a workspace, which needs no {GUARDRAILS}; run factory init in each repo")
    written = []
    path = os.path.join(root, GUARDRAILS)
    if os.path.lexists(path):
        print(f"{GUARDRAILS} is there already; it is left as it is")
    else:
        if test is None:
            test = _ask("The command that runs the tests, empty for none")
            if test and not test_paths:
                test_paths = _ask("The files that hold tests, as globs with a space between them, such as tests/**, "
                                  "empty for none").split()
        test = test.strip()
        config = {"version": 1, "checks": [{"id": "tests", "run": test}] if test else []}
        if test_paths:
            config["testPaths"] = list(test_paths)
        write_json(path, config)
        written.append(GUARDRAILS)
        print(f"Wrote {GUARDRAILS}, " + (f"with the check: {test}" if test else "without a check"))
        if test and not test_paths:
            print("Without testPaths, a build cannot prove that a new test fails without the new code")
    if git(root, "check-ignore", "-q", f"{IGNORED}x", check=False).returncode != 0:
        ignore = os.path.join(root, ".gitignore")
        text = read_text(ignore) if os.path.exists(ignore) else ""
        write_text(ignore, text + ("\n" if text and not text.endswith("\n") else "") + IGNORED + "\n")
        written.append(".gitignore")
        print(f"Added {IGNORED} to .gitignore")
    if written:
        print("\nCommit this, because the factory reads the last commit and starts a ticket only in a clean tree:")
        for argv in (["git", "add", *written], ["git", "commit", "-m", "Set up the factory"]):
            print("  " + shlex.join(argv if same_path(os.getcwd(), root) else [argv[0], "-C", root, *argv[1:]]))
    else:
        print("Nothing to do")
    return 0


def _ask(question):
    print(f"{question}: ", end="", flush=True)
    answer = sys.stdin.readline() if sys.stdin else ""
    if not answer:      # not even a newline: nobody is there to answer
        print()
        raise FactoryError("no answer; in a script, give the test command with --test <command>, or --test '' "
                           "for none. Nothing is written")
    return answer.strip()
