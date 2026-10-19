import os
import psutil
import tracemalloc
import ijson
from pathlib import Path

process = psutil.Process(os.getpid())


def ram_mb():
    return process.memory_info().rss / (1024 ** 2)


def json_load(path):
    path = Path(path)
    tracemalloc.start()

    try:
        ram_before = ram_mb()

        data = {"modules": {}}
        with path.open("rb") as f:
            for module_name, module_data in ijson.kvitems(f, "modules"):
                data["modules"][module_name] = module_data

        ram_after = ram_mb()
        current, peak = tracemalloc.get_traced_memory()

        print(f"File size        : {path.stat().st_size / 1024**2:.4f} MB")
        print(f"RAM before       : {ram_before:.4f} MB")
        print(f"RAM after        : {ram_after:.4f} MB")
        print(f"RSS difference   : {ram_after - ram_before:.4f} MB")
        print(f"Python allocated : {current / 1024**2:.4f} MB")
        print(f"Peak allocation  : {peak / 1024**2:.4f} MB")

        return data
    finally:
        tracemalloc.stop()


json_content = json_load(
    "C:/Bhuvanesh/formal_tool/dynamic_rtl_trace/"
    "Design/calibration_design/yosys_file/netlist.json"
)