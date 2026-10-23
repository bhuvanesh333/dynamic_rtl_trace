"""Benchmark the disk-backed module loader without retaining the full netlist."""

import argparse
import gc
import json
import sys
import threading
import time
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rtl_netlist.loading.ijson_loader import IjsonModuleStore

DEFAULT_INPUT = ROOT / "Design/Opentitan_rtl_and_csv/yosys_file/netlist.json"
MIB = 1024 ** 2


class Measurement:
    """Sample process RSS every 20 ms, including native parser allocations."""

    def __enter__(self):
        self.process = psutil.Process()
        self.before = self.process.memory_info().rss
        self.peak = self.before
        self.stop = threading.Event()
        self.started = time.perf_counter()
        self.thread = threading.Thread(target=self.sample, daemon=True)
        self.thread.start()
        return self

    def sample(self):
        while not self.stop.wait(0.02):
            self.peak = max(self.peak, self.process.memory_info().rss)

    def __exit__(self, *args):
        self.seconds = time.perf_counter() - self.started
        self.after = self.process.memory_info().rss
        self.stop.set()
        self.thread.join()
        self.peak = max(self.peak, self.after)

    def result(self):
        return {
            "seconds": round(self.seconds, 4),
            "rss_before_mib": round(self.before / MIB, 2),
            "rss_after_mib": round(self.after / MIB, 2),
            "rss_delta_mib": round((self.after - self.before) / MIB, 2),
            "sampled_peak_rss_mib": round(self.peak / MIB, 2),
        }


def open_result(store, measurement):
    result = measurement.result()
    result.update(cache_reused=store.cache_reused, modules=len(store),
                  cache_path=str(store.cache_path))
    return result


def describe_open(label, result):
    description = ("Opened existing cache; source modules were not extracted or written again"
                   if result["cache_reused"] else
                   "Read source JSON, wrote module files, and built hierarchy metadata in RAM")
    print(f"{label}: {description}\n{result}", flush=True)


def benchmark(path, cache_size, cache_dir=None):
    report = {"input": str(path), "input_mib": round(path.stat().st_size / MIB, 2),
              "cache_size": cache_size, "phases": {}}
    print(f"Input: {path}\nSize: {report['input_mib']} MiB", flush=True)
    with TemporaryDirectory(prefix="ijson_benchmark_") as directory:
        # Constructor streams the input, writes per-module files and builds metadata.
        print("Opening IjsonModuleStore (build or reuse persistent cache)...", flush=True)
        with Measurement() as measurement:
            store = IjsonModuleStore(path, cache_size=cache_size, cache_dir=cache_dir)
        with store:
            label = "cache_open" if store.cache_reused else "first_import"
            result = open_result(store, measurement)
            report["phases"][label] = result
            report["modules"] = len(store)
            report["cache_reused"] = store.cache_reused
            report["cache_path"] = str(store.cache_path)
            describe_open(label, result)
            read_seconds = 0.0
            write_seconds = 0.0
            output_path = Path(directory) / "modules_roundtrip.json"
            print("Reading each module and writing a streamed modules JSON...", flush=True)
            with Measurement() as measurement:
                with output_path.open("w", encoding="utf-8") as output:
                    output.write('{"modules":{')
                    for index, name in enumerate(store):
                        started = time.perf_counter()
                        module = store[name]
                        read_seconds += time.perf_counter() - started
                        started = time.perf_counter()
                        if index:
                            output.write(",")
                        output.write(json.dumps(name) + ":")
                        json.dump(module, output, ensure_ascii=False, separators=(",", ":"))
                        write_seconds += time.perf_counter() - started
                        del module
                        if (index + 1) % 5000 == 0:
                            print(f"  {index + 1:,}/{len(store):,} modules", flush=True)
                    output.write("}}")
                # Closing flushes Python buffers; timings do not guarantee physical disk sync.
            phase = measurement.result()
            phase.update(module_read_seconds=round(read_seconds, 4),
                         serialization_and_write_seconds=round(write_seconds, 4),
                         output_mib=round(output_path.stat().st_size / MIB, 2))
            report["phases"]["module_read_and_export"] = phase
            print(f"Read/export: {phase}", flush=True)
            # Export is benchmark-only and contains modules, not other root metadata.
    gc.collect()
    report["rss_after_cleanup_mib"] = round(psutil.Process().memory_info().rss / MIB, 2)
    return report


def benchmark_import(path, cache_size, cache_dir=None):
    report = {"input": str(path), "input_mib": round(path.stat().st_size / MIB, 2),
              "cache_size": cache_size, "phases": {}}
    for attempt in range(2):
        print(f"Opening store: {path}", flush=True)
        with Measurement() as measurement:
            store = IjsonModuleStore(path, cache_size=cache_size, cache_dir=cache_dir)
        with store:
            result = open_result(store, measurement)
            label = ("cache_reopen" if attempt else
                     "cache_open" if store.cache_reused else "first_import")
            report["phases"][label] = result
            describe_open(label, result)
        del store
        gc.collect()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--cache-size", type=int, default=2)
    parser.add_argument("--import-only", action="store_true",
                        help="Measure opening and reopening the persistent cache; skip export")
    parser.add_argument("--fresh-import", action="store_true",
                        help="Use an isolated empty cache to measure actual first import, then clean it up")
    parser.add_argument("--report", type=Path, default=ROOT / "logs/ijson_benchmark_report.json")
    args = parser.parse_args()
    if args.cache_size < 1:
        parser.error("--cache-size must be at least 1")
    run = benchmark_import if args.import_only else benchmark
    context = TemporaryDirectory(prefix="ijson_fresh_benchmark_") if args.fresh_import else nullcontext(None)
    with context as cache_dir:
        report = run(args.input.resolve(), args.cache_size, cache_dir=cache_dir)
    report["fresh_import_requested"] = args.fresh_import
    report["benchmark_cache_retained"] = not args.fresh_import
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    archive = args.report.with_name(args.report.stem + datetime.now().strftime("_%Y%m%d_%H%M%S_%f") + args.report.suffix)
    archive.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Report: {args.report}\nArchived report: {archive}", flush=True)
    if args.fresh_import:
        print("Isolated benchmark cache cleaned up; existing persistent cache unchanged.", flush=True)
    else:
        print("Persistent cache retained. Use --fresh-import to measure source extraction and disk writes.", flush=True)


if __name__ == "__main__":
    main()
