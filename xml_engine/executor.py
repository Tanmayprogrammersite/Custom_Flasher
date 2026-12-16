
from xml_engine.parser import parse_motorola_xml
from xml_engine.validator import validate_motorola_xml


class MotorolaXMLPreview:
    """Read-only Motorola firmware XML preview."""

    def load(self, xml_path, firmware_dir=None):
        parsed = parse_motorola_xml(xml_path)

        if not parsed["success"]:
            return {
                "success": False,
                "execution_enabled": False,
                "message": parsed["message"],
                "steps": [],
                "validation": None,
            }

        validation = validate_motorola_xml(
            parsed,
            firmware_dir
        )

        return {
            "success": True,
            "execution_enabled": False,
            "message": "XML loaded for preview only.",
            "metadata": parsed["metadata"],
            "steps": parsed["steps"],
            "validation": validation,
        }

    @staticmethod
    def execute(*args, **kwargs):
        return {
            "success": False,
            "message": (
                "XML execution is disabled in this version. "
                "No firmware commands were executed."
            ),
        }
