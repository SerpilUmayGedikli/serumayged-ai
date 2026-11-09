from pathlib import Path

def repository_root(start: Path) -> Path:
    """Return a repository root containing README.md without network access."""
    for candidate in (start, *start.parents):
        if (candidate / "README.md").is_file():
            return candidate
    raise FileNotFoundError("README.md was not found above start")
