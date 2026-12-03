"""Package public source only. No environment files, credentials, or raw data."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
TOP = ["README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "Makefile", "AGENTS.md",
       "pyproject.toml", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
       ".gitignore", ".editorconfig"]
DIRECTORIES = ["src", "scripts", "demo", "docs", "tests", ".github"]
with ZipFile(ROOT / "dist/flexproof-source.zip", "w", ZIP_DEFLATED, compresslevel=9) as bundle:
    for name in TOP:
        bundle.write(ROOT / name, f"flexproof/{name}")
    for folder in DIRECTORIES:
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                bundle.write(path, f"flexproof/{path.relative_to(ROOT)}")
