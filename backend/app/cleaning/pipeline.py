from pathlib import Path

from app.models.dataset import Dataset


def version_file_path(base_dir: Path, version: int) -> Path:
    return base_dir / f"v{version}.csv"


def next_version(current: int) -> int:
    return max(0, current) + 1


def resolve_version_path(dataset: Dataset, settings, user_id: int, version: int | None = None) -> Path:
    base = settings.resolve_path(settings.PROCESSED_DIR) / str(user_id) / str(dataset.id)
    ver = version if version is not None else dataset.current_version
    if ver <= 0:
        raise FileNotFoundError("尚无清洗版本")
    return version_file_path(base, ver)


def list_version_files(base_dir: Path) -> list[Path]:
    if not base_dir.exists():
        return []
    files = sorted(base_dir.glob("v*.csv"), key=lambda p: int(p.stem[1:]) if p.stem[1:].isdigit() else 0)
    return files
