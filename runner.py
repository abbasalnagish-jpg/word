"""In-process runner for plain-Python scripts + syntax checking.

How it works (and its honest limits):
  - Plain Python files are executed with exec() in a worker thread while
    stdout/stderr are redirected into a buffer. The thread is joined with
    a timeout; if the script is still running after the timeout we report
    a "timeout" state (a daemon thread cannot be force-killed, so a
    runaway script keeps spinning in the background until the app is
    closed — this is a documented limitation of the mobile version).
  - Flet GUI scripts (import flet + ft.run/flet.run) are REFUSED with an
    explanation: a GUI app would block the IDE's own UI thread forever.
    For those, the syntax check is offered instead.
"""

import io
import re
import sys
import threading
import traceback
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass

_FLET_IMPORT = re.compile(r"^\s*(import\s+flet\b|from\s+flet\s+import)", re.M)
_FLET_RUN = re.compile(r"\b(?:ft|flet)\.(?:run|app)\s*\(")


def is_flet_script(source: str) -> bool:
    return bool(_FLET_IMPORT.search(source) and _FLET_RUN.search(source))


@dataclass
class RunResult:
    status: str  # "ok" | "error" | "timeout" | "flet"
    output: str = ""
    error: str = ""


def run_python(source: str, filename: str = "<script>", timeout: float = 10.0) -> RunResult:
    if is_flet_script(source):
        return RunResult(
            status="flet",
            error=(
                "This is a Flet GUI app (it calls ft.run). GUI apps cannot be "
                "run inside the IDE — they would block the editor forever. "
                "Use Check to verify the syntax, then build/run the app with "
                "Flet to see its interface."
            ),
        )

    buffer = io.StringIO()
    outcome: dict = {}
    real_stdout, real_stderr = sys.stdout, sys.stderr

    def target():
        try:
            with redirect_stdout(buffer), redirect_stderr(buffer):
                code = compile(source, filename, "exec")
                exec(code, {"__name__": "__main__", "__file__": filename})
            outcome["ok"] = True
        except BaseException:  # noqa: BLE001 - report anything the script raises
            outcome["error"] = traceback.format_exc()

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(timeout)

    if thread.is_alive():
        # The runaway thread still owns the redirected streams; hand the
        # real streams back so the IDE itself can keep printing/logging.
        # (The daemon thread cannot be killed — documented limitation.)
        sys.stdout, sys.stderr = real_stdout, real_stderr
        return RunResult(status="timeout", output=buffer.getvalue())
    if "error" in outcome:
        return RunResult(status="error", output=buffer.getvalue(), error=outcome["error"])
    return RunResult(status="ok", output=buffer.getvalue())


def syntax_check(source: str, filename: str = "<script>"):
    """Return (ok, line, message). line is 1-based or None."""
    try:
        compile(source, filename, "exec")
        return True, None, ""
    except SyntaxError as ex:
        return False, ex.lineno, f"{ex.msg} (line {ex.lineno})"
    except ValueError as ex:  # e.g. null bytes in source
        return False, None, str(ex)
