#!/usr/bin/env python

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import numpy as np
from Cython.Build import cythonize
from setuptools import Extension
from setuptools import find_packages
from setuptools import setup

ROOT = Path(__file__).resolve().parent
RANGER_SUBMODULE_DIR = ROOT / "ranger" / "cpp_version"
RANGER_FLAT_SOURCE_DIR = ROOT / "ranger" / "src"
VENDORED_RANGER_DIR = ROOT / "skranger" / "ranger"

about: dict[str, str] = {}
with (ROOT / "skranger" / "_version.py").open("r", encoding="utf-8") as f:
    exec(f.read(), about)

VERSION = about["__version__"]


def prepare_ranger_source() -> None:
    """Ensure `skranger/ranger` contains the vendored C++ ranger source.

    During development builds we copy from `ranger/cpp_version`. During wheel
    builds from an sdist, only `skranger/ranger` is expected to exist.
    """
    if RANGER_SUBMODULE_DIR.exists():
        shutil.rmtree(VENDORED_RANGER_DIR, ignore_errors=True)
        shutil.copytree(RANGER_SUBMODULE_DIR, VENDORED_RANGER_DIR, symlinks=False)
        resolve_symlink_placeholders(RANGER_SUBMODULE_DIR, VENDORED_RANGER_DIR)
        copy_flat_ranger_sources()
        disambiguate_ranger_make_unique()
        return

    if not VENDORED_RANGER_DIR.exists():
        raise FileNotFoundError(
            "Unable to find ranger C++ sources. Expected either "
            f"'{RANGER_SUBMODULE_DIR}' (git submodule) or '{VENDORED_RANGER_DIR}' "
            "(vendored source from sdist)."
        )


def disambiguate_ranger_make_unique() -> None:
    """Rewrite unqualified `make_unique` calls for Windows compatibility."""
    source_suffixes = {".h", ".hpp", ".c", ".cc", ".cpp", ".cxx", ".ipp", ".inl"}

    for root, _, files in os.walk(VENDORED_RANGER_DIR, topdown=False):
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


def resolve_symlink_placeholders(source_root: Path, destination_root: Path) -> None:
    """Resolve Windows git symlink placeholders copied as plain text files."""
    for dest_path in destination_root.rglob("*"):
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

        source_path = source_root / dest_path.relative_to(destination_root)
        target_path = (source_path.parent / contents).resolve()
        if not target_path.is_file():
            continue

        target_contents = target_path.read_text(encoding="utf-8")
        dest_path.write_text(target_contents, encoding="utf-8")


def copy_flat_ranger_sources() -> None:
    """Copy flat ranger source files expected by Cython include paths."""
    if not RANGER_FLAT_SOURCE_DIR.exists():
        return

    destination_src_dir = VENDORED_RANGER_DIR / "src"
    destination_src_dir.mkdir(parents=True, exist_ok=True)

    for source_file in RANGER_FLAT_SOURCE_DIR.iterdir():
        if source_file.is_file():
            shutil.copy2(source_file, destination_src_dir / source_file.name)


def find_pyx_files(directory: str, files: list[str] | None = None) -> list[str]:
    """Recursively find all Cython extension files."""
    if files is None:
        files = []

    for file in os.listdir(directory):
        path = os.path.join(directory, file)
        if os.path.isfile(path) and path.endswith(".pyx"):
            files.append(path.replace(os.path.sep, ".")[:-4])
        elif os.path.isdir(path):
            find_pyx_files(path, files)

    return files


prepare_ranger_source()

include_dirs = [
    str(ROOT),
    str(ROOT / "skranger"),
    str(VENDORED_RANGER_DIR / "src"),
    str(VENDORED_RANGER_DIR / "src" / "Forest"),
    str(VENDORED_RANGER_DIR / "src" / "Tree"),
    str(VENDORED_RANGER_DIR / "src" / "utility"),
    np.get_include(),
]


def create_extension(module_name: str) -> Extension:
    """Create a setuptools build extension for a Cython extension file."""
    path = module_name.replace(".", os.path.sep) + ".pyx"

    if os.name == "nt":
        extra_compile_args = ["/EHsc", "/std:c++17"]
        extra_link_args = []
    else:
        extra_compile_args = ["-std=c++11", "-Wall"]
        extra_link_args = ["-std=c++11", "-g"]

    return Extension(
        module_name,
        sources=[path],
        include_dirs=include_dirs,
        language="c++",
        extra_compile_args=extra_compile_args,
        extra_link_args=extra_link_args,
        define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
    )


ext_modules = [create_extension(name) for name in find_pyx_files("skranger")]

with (ROOT / "README.rst").open("r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="skranger",
    version=VERSION,
    description="Python bindings for C++ ranger random forests",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    author="Christopher Flynn",
    author_email="crf204@gmail.com",
    license="GPL-3.0-or-later",
    url="https://github.com/crflynn/skranger",
    project_urls={
        "Documentation": "https://skranger.readthedocs.io/en/latest/",
        "Repository": "https://github.com/crflynn/skranger",
        "Changelog": "https://github.com/crflynn/skranger/blob/master/CHANGELOG.rst",
    },
    keywords=["random", "forest", "ranger", "machine", "learning"],
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "Programming Language :: C++",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3 :: Only",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering",
    ],
    python_requires=">=3.9",
    install_requires=["numpy>=1.23", "scikit-learn>=1.0"],
    packages=find_packages(exclude=["tests", "tests.*", "docs", "docs.*"]),
    ext_modules=cythonize(
        ext_modules,
        gdb_debug=False,
        force=True,
        annotate=False,
        compiler_directives={"language_level": "3"},
    ),
    package_data={
        "skranger": ["*.pxd", "*.pyx", "*.h", "ranger/**/*"],
    },
    include_package_data=False,
    zip_safe=False,
)
