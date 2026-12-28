"""Run manage.py with the project's Python 3.10 packages if its venv launcher is stale."""

import runpy
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "venv" / "Lib" / "site-packages"))
if "--production" in sys.argv:
    sys.argv.remove("--production")
    os.environ["DJANGO_DEBUG"] = "false"
runpy.run_path(str(ROOT / "manage.py"), run_name="__main__")
