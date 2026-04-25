from pathlib import Path
from zipfile import ZipFile

from paper_format_normalizer.rules import load_rule_set


def extract_and_validate_rulepack(zip_path: Path, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(zip_path, "r") as archive:
        for member in archive.namelist():
            member_path = Path(member)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError("Unsafe zip entry detected")
        archive.extractall(destination)

    load_rule_set(destination)
    return destination
