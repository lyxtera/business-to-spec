"""Load the Hermes plugin as an importable package for tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_NAME = "business_to_spec"


def load_plugin():
    """Import plugin modules under the business_to_spec package name."""
    if PACKAGE_NAME in sys.modules and hasattr(sys.modules[PACKAGE_NAME], "register"):
        return sys.modules[PACKAGE_NAME]

    spec = importlib.util.spec_from_file_location(
        PACKAGE_NAME,
        PLUGIN_ROOT / "__init__.py",
        submodule_search_locations=[str(PLUGIN_ROOT)],
    )
    if spec is None or spec.loader is None:
        raise ImportError("Could not load business-to-spec plugin")

    module = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE_NAME] = module
    spec.loader.exec_module(module)
    return module
