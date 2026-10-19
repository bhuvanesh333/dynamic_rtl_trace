
import json
import os
import psutil
import tracemalloc
from pathlib import Path

process = psutil.Process(os.getpid())

def ram_mb():
    return process.memory_info().rss / (1024 ** 2)

def json_load(path):
    path = Path(path)

    tracemalloc.start()

    ram_before = ram_mb()

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    ram_after = ram_mb()
    current, peak = tracemalloc.get_traced_memory()

    print(f"File size        : {path.stat().st_size / 1024**2:.4f} MB")
    print(f"RAM before       : {ram_before:.4f} MB")
    print(f"RAM after        : {ram_after:.4f} MB")
    print(f"RSS difference   : {ram_after - ram_before:.4f} MB")
    print(f"Python allocated : {current / 1024**2:.4f} MB")
    print(f"Peak allocation  : {peak / 1024**2:.4f} MB")

    tracemalloc.stop()
    return data

json_content = json_load(
    "C:/Bhuvanesh/formal_tool/dynamic_rtl_trace/Design/calibration_design/yosys_file/netlist.json"
)
