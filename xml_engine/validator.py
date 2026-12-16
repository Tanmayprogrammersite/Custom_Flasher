
from pathlib import Path, PurePosixPath, PureWindowsPath


KNOWN_OPERATIONS = {
    "flash",
    "erase",
    "getvar",
    "reboot",
    "reboot-bootloader",
    "oem",
    "continue",
    "boot",
    "set_active",
    "download",
}


def validate_motorola_xml(parsed_data, firmware_dir=None):
    """
    Validate parsed Motorola firmware XML.

    This function only checks data.
    It never executes firmware commands.
    """

    errors = []
    warnings = []

    if not isinstance(parsed_data, dict):
        return {
            "success": False,
            "errors": ["Invalid parser result."],
            "warnings": [],
            "steps_checked": 0,
        }

    if not parsed_data.get("success"):
        return {
            "success": False,
            "errors": [
                parsed_data.get("message", "XML parsing failed.")
            ],
            "warnings": [],
            "steps_checked": 0,
        }

    steps = parsed_data.get("steps", [])

    if not isinstance(steps, list):
        return {
            "success": False,
            "errors": ["Invalid firmware steps list."],
            "warnings": [],
            "steps_checked": 0,
        }

    base_dir = None

    if firmware_dir is not None:
        try:
            base_dir = Path(firmware_dir).resolve(strict=True)
            if not base_dir.is_dir():
                raise ValueError("Firmware path is not a directory.")
        except (OSError, ValueError) as error:
            errors.append(f"Invalid firmware directory: {error}")

    for step in steps:
        number = step.get("number", "?")
        operation = str(step.get("operation", "unknown")).lower()
        partition = str(step.get("partition", "")).strip()
        filename = str(step.get("filename", "")).strip()

        prefix = f"Step {number}"

        if operation not in KNOWN_OPERATIONS:
            warnings.append(
                f"{prefix}: Unknown operation '{operation}'."
            )

        if operation == "flash":
            if not partition:
                errors.append(
                    f"{prefix}: Flash step has no partition."
                )

            if not filename:
                errors.append(
                    f"{prefix}: Flash step has no image filename."
                )

        if operation == "erase" and not partition:
            warnings.append(
                f"{prefix}: Erase step has no partition."
            )

        if filename:
            posix_path = PurePosixPath(filename)
            windows_path = PureWindowsPath(filename)

            if (
                posix_path.is_absolute()
                or windows_path.is_absolute()
                or windows_path.drive
                or ".." in posix_path.parts
                or ".." in windows_path.parts
            ):
                errors.append(
                    f"{prefix}: Unsafe firmware filename: {filename}"
                )
                continue

            if base_dir is not None:
                try:
                    image_path = (base_dir / filename).resolve(
                        strict=False
                    )
                    image_path.relative_to(base_dir)

                    if not image_path.is_file():
                        warnings.append(
                            f"{prefix}: Firmware file not found: "
                            f"{filename}"
                        )

                except (OSError, ValueError):
                    errors.append(
                        f"{prefix}: Invalid firmware file path."
                    )

    warnings.extend(parsed_data.get("warnings", []))

    return {
        "success": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "steps_checked": len(steps),
        "message": (
            "Validation passed."
            if not errors
            else "Validation found errors."
        ),
    }
