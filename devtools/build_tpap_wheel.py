"""Build python-kasa-tpap: this fork packaged as the importable module kasa_tpap.

Home Assistant installs python-kasa for its built-in tplink integration and for
other integrations (pytapo pulls it in unpinned), so a fork published under the
python-kasa name gets replaced whenever another requirement upgrades it. The
same code under its own distribution and module name can be installed next to
any python-kasa without either one overwriting the other.

Usage: python devtools/build_tpap_wheel.py [--out dist]
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "kasa"
DIST_NAME = "python-kasa-tpap"
MODULE = "kasa_tpap"

IMPORT_RE = re.compile(r"^(\s*)(from|import)(\s+)kasa(?=[.\s]|$)", re.MULTILINE)
VERSION_LOOKUP = 'version("python-kasa")'


def rewrite(text: str) -> str:
    """Point every kasa import at kasa_tpap; leave strings and other names alone."""
    text = IMPORT_RE.sub(rf"\1\2\3{MODULE}", text)
    return text.replace(VERSION_LOOKUP, f'version("{DIST_NAME}")')


def copy_package(target: Path) -> None:
    """Copy kasa/ to target with every kasa import rewritten."""
    shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__"))
    for path in target.rglob("*.py"):
        path.write_text(rewrite(path.read_text()))
    leftover = [
        str(path.relative_to(target))
        for path in target.rglob("*.py")
        if re.search(r"^\s*(from|import)\s+kasa(?=[.\s]|$)", path.read_text(), re.M)
    ]
    if leftover:
        sys.exit(f"kasa imports left after rewrite: {leftover}")


def pyproject(source: dict) -> str:
    """Return the pyproject.toml of the renamed distribution."""
    project = source["project"]
    deps = "".join(f"  {dep!r},\n" for dep in project["dependencies"])
    speedups = ", ".join(
        repr(dep) for dep in project["optional-dependencies"]["speedups"]
    )
    return f"""[project]
name = "{DIST_NAME}"
version = "{project["version"]}"
description = "python-kasa with the TPAP transport, importable as {MODULE}"
license = {{text = "GPL-3.0-or-later"}}
readme = "README.md"
requires-python = "{project["requires-python"]}"
dependencies = [
{deps}]

[project.optional-dependencies]
speedups = [{speedups}]

[project.urls]
"Repository" = "https://github.com/thehamsti/python-kasa"

[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
include = ["/{MODULE}"]
"""


def main() -> None:
    """Build the python-kasa-tpap wheel into --out."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()

    source = tomllib.loads((ROOT / "pyproject.toml").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        build = Path(tmp)
        copy_package(build / MODULE)
        (build / "pyproject.toml").write_text(pyproject(source))
        shutil.copy(ROOT / "LICENSE", build / "LICENSE")
        (build / "README.md").write_text(
            f"# {DIST_NAME}\n\n"
            f"python-kasa {source['project']['version']} from "
            "https://github.com/thehamsti/python-kasa (TPAP transport, "
            "python-kasa#1592), packaged as the module "
            f"`{MODULE}` so it can sit next to python-kasa.\n"
        )
        args.out.mkdir(parents=True, exist_ok=True)
        uv = shutil.which("uv")
        if uv is None:
            sys.exit("uv is required to build the wheel")
        subprocess.run(  # noqa: S603
            [
                uv,
                "build",
                "--wheel",
                "--out-dir",
                str(args.out.resolve()),
                str(build),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
