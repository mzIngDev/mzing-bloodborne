"""Repository paths for the Python tests (run: python3 -m unittest discover -s tests)."""
import os
import sys
from pathlib import Path

# These tests drive the Tk window; the shared Qt launcher has its own (comun/launcher_qt/tests).
os.environ.setdefault('MZING_TK_LAUNCHER', '1')

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / 'scripts') not in sys.path:
    sys.path.insert(0, str(ROOT / 'scripts'))


def _under_wine():
    """True under Wine (the cross build's test runs), which lacks Windows' file locks, OneDrive's
    attributes and some process behaviour; those tests still run on Windows itself."""
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
        return hasattr(ctypes.windll.ntdll, 'wine_get_version')
    except (AttributeError, OSError):
        return False


UNDER_WINE = _under_wine()
