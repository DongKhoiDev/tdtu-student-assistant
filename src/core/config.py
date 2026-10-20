"""Đường dẫn cấu hình dùng chung cho các module src/core."""

from pathlib import Path


def resolve_config_path(config_path: str) -> Path:
    """Resolve config path, trying project root if relative path doesn't exist."""
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        project_root = Path(__file__).resolve().parents[2]
        alt = (project_root / config_path).resolve()
        if alt.exists():
            return alt
    return cfg_path
