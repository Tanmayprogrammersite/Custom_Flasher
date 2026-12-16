
import xml.etree.ElementTree as ET
from pathlib import Path


MAX_XML_SIZE = 10 * 1024 * 1024  # 10 MB


class MotorolaXMLParser:
    """Read-only parser for Motorola flashfile.xml firmware files."""

    def __init__(self):
        self.steps = []
        self.metadata = {}
        self.warnings = []

    def parse(self, xml_path):
        self.steps = []
        self.metadata = {}
        self.warnings = []

        path = Path(xml_path)

        # Check that the file exists.
        if not path.is_file():
            return self._error("XML file does not exist.")

        # Only accept XML files.
        if path.suffix.lower() != ".xml":
            return self._error("Only XML files are supported.")

        # Prevent unexpectedly large files from being loaded.
        try:
            if path.stat().st_size > MAX_XML_SIZE:
                return self._error("XML file is too large (10 MB limit).")
        except OSError as error:
            return self._error(f"Could not access file: {error}")

        # Parse the XML.
        try:
            tree = ET.parse(path)
            root = tree.getroot()
        except ET.ParseError as error:
            return self._error(f"Invalid XML: {error}")
        except OSError as error:
            return self._error(f"Could not read XML: {error}")

        self.metadata = {
            "filename": path.name,
            "root_tag": self._clean_tag(root.tag),
        }

        # Extract Motorola firmware steps.
        step_elements = [
            element
            for element in root.iter()
            if self._clean_tag(element.tag).lower() == "step"
        ]

        if not step_elements:
            self.warnings.append("No <step> elements were found.")

        for index, element in enumerate(step_elements, start=1):
            attributes = dict(element.attrib)
            operation = attributes.get("operation", "unknown")
            partition = attributes.get("partition", "")
            filename = (element.text or "").strip()

            self.steps.append({
                "number": index,
                "operation": operation,
                "partition": partition,
                "filename": filename,
                "attributes": attributes,
            })

        return {
            "success": True,
            "metadata": self.metadata,
            "steps": self.steps,
            "warnings": self.warnings,
            "message": f"Found {len(self.steps)} firmware steps.",
        }

    def _error(self, message):
        return {
            "success": False,
            "metadata": {},
            "steps": [],
            "warnings": [],
            "message": message,
        }

    @staticmethod
    def _clean_tag(tag):
        """Remove an optional XML namespace from a tag."""
        return tag.split("}", 1)[-1] if "}" in tag else tag


def parse_motorola_xml(xml_path):
    """Convenience function for other parts of Custom Flasher."""
    parser = MotorolaXMLParser()
    return parser.parse(xml_path)
