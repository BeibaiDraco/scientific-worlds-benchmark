"""Process boundary for a trusted model client. The Linux worker executes all science."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from interrupts import guarded

MAX_BYTES = 16 * 1024 * 1024
COMMON_ENV = ("HOME", "PATH", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "XDG_RUNTIME_DIR",
              "SSL_CERT_FILE", "SSL_CERT_DIR", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
              "https_proxy", "http_proxy", "no_proxy")


def environment(extra=()):
    return {k: os.environ[k] for k in (*COMMON_ENV, *extra) if k in os.environ}


def executable(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f"Install {name!r} on the evaluation host and make it executable on PATH.")
    return str(Path(path).absolute())


def left(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise TimeoutError("Provider deadline expired. Usage is unknown.")
    return seconds


def kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


@guarded
def invoke(argv, payload, cwd, env, deadline, evidence):
    """Keep partial evidence on interruption. Never repeat a request."""
    left(deadline)
    target = evidence / "stdout.jsonl"
    with target.open("xb") as out, (evidence / "stderr.txt").open("xb") as err:
        with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=cwd,
                              env=env, start_new_session=True) as proc:
            try:
                proc.communicate(payload, timeout=left(deadline))
            except BaseException as error:
                kill_group(proc)
                if isinstance(error, subprocess.TimeoutExpired):
                    raise TimeoutError("Provider timed out. Usage is unknown.") from None
                raise
    if target.stat().st_size > MAX_BYTES:
        raise ValueError("Provider transcript exceeds 16 MiB.")
    if proc.returncode:
        raise ValueError(f"Model client exited with code {proc.returncode}. Inspect its local diagnostics.")
    return target


class CommandClient:
    """One JSON request and response per invocation of an operator-supplied executable."""
    def __init__(self, model, adapter, env_names=()):
        self.model = model
        self.path = Path(adapter).expanduser().resolve(strict=True)
        if not self.path.is_file() or not os.access(self.path, os.X_OK):
            raise ValueError("The adapter must be an executable file.")
        self.env = environment(env_names)

    def check_login(self):
        # An adapter may use a local model. Bind its entry point without running user code here.
        import hashlib
        with self.path.open("rb") as fp:
            return "sha256:" + hashlib.file_digest(fp, "sha256").hexdigest()

    def completion(self, prompt, limit, deadline, evidence):
        evidence.mkdir(mode=0o700)
        request = {"model": self.model, "prompt": prompt, "max_output_tokens": limit,
                   "timeout_seconds": left(deadline)}
        with tempfile.TemporaryDirectory(prefix="brain-adapter-") as cwd:
            path = invoke([self.path], json.dumps(request).encode() + b"\n", cwd, self.env, deadline, evidence)
        reply = json.loads(path.read_bytes())
        if not isinstance(reply, dict) or reply.get("model") != self.model:
            raise ValueError("The adapter must return the actual requested model ID.")
        text, used = reply.get("text"), reply.get("output_tokens")
        if not isinstance(text, str) or not text.strip() or type(used) is not int or used < 0:
            raise ValueError("The adapter must return text and a measured, nonnegative integer output_tokens.")
        return text, used
