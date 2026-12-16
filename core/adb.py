
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADB = ROOT / "tools" / "adb.exe"


def run_adb(*args, timeout=30):
    command = [str(ADB), *args]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        output = result.stdout + result.stderr

        return result.returncode == 0, output

    except subprocess.TimeoutExpired:
        return False, "ADB command timed out."

    except FileNotFoundError:
        return False, "adb.exe was not found in the tools folder."


def get_devices():
    success, output = run_adb("devices")

    if not success:
        return []

    devices = []

    for line in output.splitlines()[1:]:
        parts = line.strip().split()

        if len(parts) >= 2:
            devices.append({
                "serial": parts[0],
                "status": parts[1]
            })

    return devices


def reboot_bootloader(serial):
    return run_adb("-s", serial, "reboot", "bootloader")


def reboot_device(serial):
    return run_adb("-s", serial, "reboot")


def sideload(serial, zip_path):
    zip_file = Path(zip_path).resolve()

    if not zip_file.is_file():
        return False, "ZIP file does not exist."

    if zip_file.suffix.lower() != ".zip":
        return False, "Only ZIP files are supported."

    return run_adb(
        "-s", serial,
        "sideload",
        str(zip_file),
        timeout=1800
    )

