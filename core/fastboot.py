
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FASTBOOT = ROOT / "tools" / "fastboot.exe"


def run_fastboot(*args, timeout=30):
    if not FASTBOOT.is_file():
        return False, "fastboot.exe not found!"

    try:
        result = subprocess.run(
            [str(FASTBOOT), *args],
            capture_output=True,
            text=True,
            timeout=timeout
        )

        output = result.stdout + result.stderr
        return result.returncode == 0, output.strip()

    except subprocess.TimeoutExpired:
        return False, "Fastboot command timed out!"

    except OSError as error:
        return False, str(error)


def get_devices():
    success, output = run_fastboot("devices")

    if not success:
        return []

    devices = []

    for line in output.splitlines():
        parts = line.split()

        if len(parts) >= 1:
            devices.append(parts[0])

    return devices


def get_product(serial):
    success, output = run_fastboot(
        "-s", serial, "getvar", "product"
    )

    return success, output


def reboot_device(serial):
    return run_fastboot("-s", serial, "reboot")


def reboot_recovery(serial):
    return run_fastboot("-s", serial, "reboot", "recovery")
