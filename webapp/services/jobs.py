from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class JobPaths:
    job_id: str
    root: Path
    uploads: Path
    outputs: Path
    rules: Path


def create_job_paths(base_dir: Path) -> JobPaths:
    job_id = uuid4().hex
    root = base_dir / job_id
    uploads = root / "uploads"
    outputs = root / "outputs"
    rules = root / "rules"

    uploads.mkdir(parents=True, exist_ok=False)
    outputs.mkdir(parents=True, exist_ok=False)
    rules.mkdir(parents=True, exist_ok=False)

    return JobPaths(
        job_id=job_id,
        root=root,
        uploads=uploads,
        outputs=outputs,
        rules=rules,
    )
