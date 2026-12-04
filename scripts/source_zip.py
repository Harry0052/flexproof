"""Package public source only. No environment files, credentials, or raw data."""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
DEST.mkdir(parents=True, exist_ok=True)
TOP = ["README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "Makefile", "AGENTS.md",
       "pyproject.toml", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
       ".gitignore", ".editorconfig", ".pre-commit-config.yaml"]
DIRECTORIES = ["src", "scripts", "demo", "docs", "tests", ".github"]
with ZipFile(DEST / "flexproof-source.zip", "w", ZIP_DEFLATED, compresslevel=9) as bundle:
    for name in TOP:
        bundle.write(ROOT / name, f"flexproof/{name}")
    for folder in DIRECTORIES:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                bundle.write(path, f"flexproof/{path.relative_to(ROOT)}")
