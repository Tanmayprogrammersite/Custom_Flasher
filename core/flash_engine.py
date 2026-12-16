from pathlib import Path
from core.fastboot import run_fastboot

PARTITIONS = [
    "dtbo",
    "vendor_boot",
    "init_boot",
    "recovery",
    "boot",
    "super"
]


def flash_image(serial, image_path, partition):
    image = Path(image_path).resolve()

    if partition not in PARTITIONS:
        return False, "Invalid partition selected!"

    if not image.is_file() or image.suffix.lower() != ".img":
        return False, "Invalid image file!"

    return run_fastboot(
        "-s", serial,
        "flash", partition,
        str(image),
        timeout=600
    )