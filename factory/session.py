"""The interactive session of a phase: its prompt file, and its start in the ticket's home, sharing the terminal."""
import os
import shutil
import signal
import subprocess
import sys

from .common import HERE, REFERENCES, FactoryError, read_text, write_text

RUNS = ".factory/runs"


def interactive():
    """Whether standard input and standard output are both a terminal."""
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


def write_prompt(home, folder, facts, name, references, description=None):
    """Writes `folder`/prompt.md: the facts, the description when there is one to tell about, and then
    prompts/`name`; and copies the `references` beside it, where the session may read them. git ignores all of
    it. Returns the path of prompt.md relative to the home."""
    write_text(os.path.join(home, RUNS, ".gitignore"), "*\n")
    text = "".join(f"{key}: {value}\n" for key, value in facts) + "\n"
    if description is not None:
        text += f"Description:\n{description.strip() or 'none'}\n\n"
    prompt = f"{folder}/prompt.md"
    write_text(os.path.join(home, prompt), text + read_text(os.path.join(HERE, "prompts", name)))
    for reference in references:
        source = os.path.join(REFERENCES, reference)
        try:
            shutil.copyfile(source, os.path.join(home, folder, reference))
        except OSError as exc:
            raise FactoryError(f"cannot copy {source}: {exc}")
    return prompt


def foreground(argv, home, **options):
    """Runs the session in the foreground of the terminal; Ctrl-C goes to it, not to the factory.
    `options` go to subprocess.Popen, such as where the child's standard streams go.

    The handler does nothing, and is not SIG_IGN: a child inherits an ignored signal, but a handler is
    reset to the default in it, so Ctrl-C also stops a session that does not handle it itself."""
    previous = signal.signal(signal.SIGINT, lambda signum, frame: None)
    try:
        try:
            child = subprocess.Popen(argv, cwd=home, **options)
        except OSError as exc:
            raise FactoryError(f"cannot start {argv[0]}: {exc}")
        code = child.wait()
    finally:
        signal.signal(signal.SIGINT, previous)
    return code if code >= 0 else 128 - code
