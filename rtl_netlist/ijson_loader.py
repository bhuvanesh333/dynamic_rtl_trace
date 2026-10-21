"""Stream netlist modules to temporary disk storage and load them on demand."""

import json
from collections import OrderedDict
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory

import ijson


class IjsonModuleStore(Mapping):
    """Dictionary-like module access with a bounded LRU cache.

    Import holds one complete module at a time, not the complete netlist.
    Cache limits count modules, not bytes; a single huge module can still be large.
    Temporary files live until close() or context-manager exit.
    """

    def __init__(self, path, cache_size=2):
        if cache_size < 1:
            raise ValueError("cache_size must be at least 1")
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Netlist file not found: {path}")
        if path.suffix.lower() != ".json":
            raise ValueError(f"Expected JSON file, got: {path.suffix}")
        self.cache_size = cache_size
        self._cache = OrderedDict()
        self._paths = {}
        self.metadata = {}
        self._directory = TemporaryDirectory(prefix="rtl_netlist_")
        self._closed = False
        try:
            with path.open("rb") as source:
                for name, module in ijson.kvitems(source, "modules", use_float=True):
                    if not isinstance(module, dict):
                        raise ValueError(f"Invalid module object: {name}")
                    target = Path(self._directory.name) / f"{len(self._paths)}.json"
                    with target.open("w", encoding="utf-8") as output:
                        json.dump(module, output, ensure_ascii=False, separators=(",", ":"))
                    self._paths[name] = target
                    info = {
                        "attributes": module.get("attributes", {}),
                        "cell_types": [(cell_name, cell.get("type"))
                                       for cell_name, cell in module.get("cells", {}).items()],
                    }
                    with target.with_suffix(".meta.json").open("w", encoding="utf-8") as output:
                        json.dump(info, output, ensure_ascii=False)
                    del info
                    del module
            # Module names are now known. Retain only actual hierarchy links;
            # primitive-cell metadata stays off the persistent in-memory index.
            for name, target in self._paths.items():
                with target.with_suffix(".meta.json").open("r", encoding="utf-8") as source:
                    info = json.load(source)
                info["cell_types"] = [(child, kind) for child, kind in info["cell_types"]
                                      if kind in self._paths]
                self.metadata[name] = info
        except ijson.JSONError as exc:
            self.close()
            raise ValueError(f"Invalid JSON file: {path}: {exc}") from exc
        except Exception:
            self.close()
            raise

    def __getitem__(self, name):
        if self._closed:
            raise RuntimeError("Module store is closed")
        if name in self._cache:
            self._cache.move_to_end(name)
            return self._cache[name]
        path = self._paths[name]
        if len(self._cache) >= self.cache_size:
            self._cache.popitem(last=False)
        with path.open("r", encoding="utf-8") as source:
            module = json.load(source)
        self._cache[name] = module
        return module

    def __contains__(self, name):
        return name in self._paths

    def __iter__(self):
        return iter(self._paths)

    def __len__(self):
        return len(self._paths)

    def close(self):
        self._cache.clear()
        self._directory.cleanup()
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
