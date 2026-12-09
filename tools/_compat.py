"""Load a relocated implementation while preserving legacy script/import paths."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys


def bridge(wrapper_file: str, canonical_relative: str, namespace: dict):
    tools = Path(wrapper_file).resolve().parent
    sys.path.insert(0, str(tools))
    target = (tools / canonical_relative).resolve()
    module_name = "_trb1_canonical_" + target.stem
    spec = spec_from_file_location(module_name, target)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load canonical implementation: {target}")
    module = module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    if namespace.get("__name__") != "__main__":
        sys.modules[namespace["__name__"]] = module
    namespace.update({key: value for key, value in vars(module).items()
                      if key not in {"__name__", "__file__", "__package__", "__loader__", "__spec__"}})
    return module
