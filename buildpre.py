from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "ranger" / "cpp_version"
FLAT_SOURCE_DIR = ROOT / "ranger" / "src"
DEST_DIR = ROOT / "skranger" / "ranger"


def copy_ranger_source() -> None:
    """Copy the ranger cpp source, following symlinks."""
    if not SOURCE_DIR.exists():
        raise FileNotFoundError(
            f"Could not find ranger submodule source at '{SOURCE_DIR}'. "
            "Run 'git submodule update --init --recursive' first."
        )

    shutil.rmtree(DEST_DIR, ignore_errors=True)
    shutil.copytree(SOURCE_DIR, DEST_DIR, symlinks=False)
    resolve_symlink_placeholders()
    copy_flat_ranger_sources()


def resolve_symlink_placeholders() -> None:
    """Resolve Windows git symlink placeholders copied as plain text files."""
    for dest_path in DEST_DIR.rglob("*"):
        if not dest_path.is_file():
            continue

        try:
            contents = dest_path.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            continue

        if "\n" in contents or "\r" in contents:
            continue
        if not contents.startswith("../"):
            continue

        source_path = SOURCE_DIR / dest_path.relative_to(DEST_DIR)
        target_path = (source_path.parent / contents).resolve()
        if not target_path.is_file():
            continue

        target_contents = target_path.read_text(encoding="utf-8")
        dest_path.write_text(target_contents, encoding="utf-8")


def disambiguate_ranger_make_unique() -> None:
    """Rewrite ranger calls to `make_unique` for Windows compatibility."""
    source_suffixes = {".h", ".hpp", ".c", ".cc", ".cpp", ".cxx", ".ipp", ".inl"}

    for root, _, files in os.walk(DEST_DIR, topdown=False):
        for file in files:
            path = Path(root) / file
            if path.suffix.lower() not in source_suffixes:
                continue
            if path.name == "utility.h":
                continue

            with path.open("r", encoding="utf-8") as f:
                contents = f.read()

            contents = re.sub(r"(?<!:)\bmake_unique\b", "::ranger::make_unique", contents)

            with path.open("w", encoding="utf-8") as f:
                f.write(contents)


def copy_flat_ranger_sources() -> None:
    """Copy flat ranger source files expected by Cython include paths."""
    if not FLAT_SOURCE_DIR.exists():
        return

    destination_src_dir = DEST_DIR / "src"
    destination_src_dir.mkdir(parents=True, exist_ok=True)

    for source_file in FLAT_SOURCE_DIR.iterdir():
        if source_file.is_file():
            shutil.copy2(source_file, destination_src_dir / source_file.name)


if __name__ == "__main__":
    copy_ranger_source()
    disambiguate_ranger_make_unique()
