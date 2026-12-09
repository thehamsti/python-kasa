"""Check that python-kasa-tpap imports without python-kasa and survives its upgrade.

Run with the interpreter of a venv where the kasa_tpap wheel and the newest
python-kasa from PyPI are both installed.
"""

import importlib.metadata
import subprocess
import sys

ISOLATED = """
import importlib
import pkgutil
import sys
import kasa_tpap
for module in pkgutil.walk_packages(kasa_tpap.__path__, "kasa_tpap."):
    if not module.name.startswith("kasa_tpap.cli"):
        importlib.import_module(module.name)
from kasa_tpap.deviceconfig import TpapParameters
from kasa_tpap.transports.tpaptransport import TpapTransport
from kasa_tpap import Device, DeviceEncryptionType
DeviceEncryptionType.Tpap
stock = sorted(n for n in sys.modules if n == "kasa" or n.startswith("kasa."))
if stock:
    sys.exit(f"kasa_tpap imported python-kasa modules: {stock}")
print("kasa_tpap", kasa_tpap.__version__)
"""


def main() -> None:
    """Import kasa_tpap in a fresh interpreter, then check the installed files."""
    subprocess.run([sys.executable, "-I", "-c", ISOLATED], check=True)  # noqa: S603
    tpap = importlib.metadata.version("python-kasa-tpap")
    stock = importlib.metadata.version("python-kasa")
    files = {str(f) for f in importlib.metadata.files("python-kasa-tpap") or []}
    if any(f.startswith("kasa/") for f in files):
        sys.exit("python-kasa-tpap ships a kasa/ package")
    if importlib.metadata.entry_points(group="console_scripts").select(
        name="kasa", module="kasa_tpap"
    ):
        sys.exit("python-kasa-tpap defines the kasa console script")
    print(f"python-kasa-tpap {tpap} installed next to python-kasa {stock}")


if __name__ == "__main__":
    main()
