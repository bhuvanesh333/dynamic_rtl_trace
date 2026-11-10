"""Stream modules into a reusable file cache and load them on demand."""

import hashlib
import json
from collections import OrderedDict
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep

import ijson
from logger import logger


class IjsonModuleStore(Mapping):
    """Disk-backed modules with a bounded LRU and persistent import index.

    Only one complete module is parsed at a time. Hierarchy metadata is retained
    in RAM, including forward references until module names are all known.
    Set persistent=False for temporary storage removed by close(). Persistent
    caches live beside the input in .ijson_cache unless cache_dir is supplied.
    """

    CACHE_VERSION = 1

    def __init__(self, path, cache_size=2, *, persistent=True, cache_dir=None):
        if cache_size < 1:
            raise ValueError("cache_size must be at least 1")
        path = Path(path).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Netlist file not found: {path}")
        if path.suffix.lower() != ".json":
            raise ValueError(f"Expected JSON file, got: {path.suffix}")
        self.cache_size = cache_size
        self._cache = OrderedDict()
        self._paths = {}
        self.metadata = {}
        self._directory = None
        self._closed = False
        self.cache_reused = False
        signature = self._signature(path)
        if persistent:
            root = Path(cache_dir) if cache_dir else path.parent / ".ijson_cache"
            root.mkdir(parents=True, exist_ok=True)
            key = hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest()
            self.cache_path = root / key
            if self.cache_path.exists():
                self._load_index(signature)
                self.cache_reused = True
                return
            self._directory = TemporaryDirectory(prefix="building_", dir=root)
        else:
            self._directory = TemporaryDirectory(prefix="rtl_netlist_")
            self.cache_path = Path(self._directory.name)
        build_path = Path(self._directory.name)
        try:
            with path.open("rb") as source:
                for name, module in ijson.kvitems(source, "modules", use_float=True):
                    if not isinstance(module, dict):
                        raise ValueError(f"Invalid module object: {name}")
                    target = build_path / f"{len(self._paths)}.json"
                    target.write_text(json.dumps(module, ensure_ascii=False,
                                                 separators=(",", ":")), encoding="utf-8")
                    self._paths[name] = target
                    self.metadata[name] = {
                        "attributes": module.get("attributes", {}),
                        "cell_types": [(child, cell.get("type"))
                                       for child, cell in module.get("cells", {}).items()],
                    }
                    del module
            # Resolve forward references in RAM; no metadata files or second disk pass.
            for info in self.metadata.values():
                info["cell_types"] = [(child, kind) for child, kind in info["cell_types"]
                                      if kind in self._paths]
                
            if self._signature(path) != signature:
                raise RuntimeError("Netlist changed during import; retry with a stable input")
            if persistent:
                index = {"source": signature, "modules": {
                    name: {"file": target.name, **self.metadata[name]}
                    for name, target in self._paths.items()}}
                (build_path / "index.json").write_text(
                    json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                for attempt in range(6):
                    try:
                        build_path.rename(self.cache_path)
                    except PermissionError as exc:
                        # A concurrent importer may have published this cache, or
                        # Windows may briefly deny the directory rename (for example,
                        # while antivirus software scans the completed cache files).
                        if (self.cache_path / "index.json").is_file():
                            self._load_index(signature)
                            self.cache_reused = True
                            break
                        if attempt == 5:
                            raise PermissionError(
                                f"Windows could not publish the schematic cache at "
                                f"{self.cache_path}. Close other runs using this netlist "
                                "and check that this folder is writable. The generated "
                                "netlist is still available."
                            ) from exc
                        sleep(0.2 * (2 ** attempt))
                    except OSError:
                        # Another importer may have published this same source concurrently.
                        if not (self.cache_path / "index.json").is_file():
                            raise
                        self._load_index(signature)
                        self.cache_reused = True
                        break
                    else:
                        self._paths = {name: self.cache_path / target.name
                                       for name, target in self._paths.items()}
                        break
                self._directory.cleanup()
                self._directory = None
        except ijson.JSONError as exc:
            self.close()
            raise ValueError(f"Invalid JSON file: {path}: {exc}") from exc
        except Exception:
            self.close()
            raise
    @classmethod
    def _signature(cls, path):
        stat = path.stat()
        return {"version": cls.CACHE_VERSION, "path": str(path), "size": stat.st_size,
                "mtime_ns": stat.st_mtime_ns, "ctime_ns": stat.st_ctime_ns}

    def _load_index(self, signature):
        with (self.cache_path / "index.json").open(encoding="utf-8") as source:
            index = json.load(source)
        if index["source"] != signature:
            raise ValueError("Cache source signature mismatch")
        for name, info in index["modules"].items():
            filename = info["file"]
            if not filename.endswith(".json") or not filename[:-5].isdigit():
                raise ValueError("Invalid module cache filename")
            target = self.cache_path / filename
            if not target.is_file():
                raise FileNotFoundError(f"Incomplete cache; remove {self.cache_path} and retry")
            self._paths[name] = target
            self.metadata[name] = {"attributes": info["attributes"],
                                   "cell_types": [tuple(link) for link in info["cell_types"]]}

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
        if self._directory is not None:
            self._directory.cleanup()
            self._directory = None
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
