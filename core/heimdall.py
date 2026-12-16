
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEIMDALL = ROOT / "tools" / "heimdall" / "heimdall.exe"


def run_heimdall(*args, timeout=30):
    if not HEIMDALL.is_file():
        return False, "heimdall.exe not found!"

    try:
        result = subprocess.run(
            [str(HEIMDALL), *args],
            cwd=str(HEIMDALL.parent),
            capture_output=True,
            text=True,
            timeout=timeout
        )

        output = result.stdout + result.stderr
        return result.returncode == 0, output.strip()

    except subprocess.TimeoutExpired:
        return False, "Heimdall command timed out!"

    except OSError as error:
        return False, str(error)


def get_version():
    return run_heimdall("version")


def detect_device():
    return run_heimdall("detect")
