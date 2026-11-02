"""Compile, simulate and structurally check the ALU using OSS CAD Suite tools."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-bin', type=Path)
    args = parser.parse_args()
    tool_bin = args.tool_bin
    if tool_bin is None:
        config = json.loads((ROOT / 'data/input.json').read_text(encoding='utf-8'))
        tool_bin = Path(config['yosys']['executable']).parent
    tool_bin = tool_bin.resolve()
    build = BASE / 'build'
    build.mkdir(exist_ok=True)
    (build / 'validation_summary.json').unlink(missing_ok=True)
    env = os.environ.copy()
    env['PATH'] = os.pathsep.join([str(tool_bin), str(tool_bin.parent / 'lib'), env.get('PATH', '')])
    env['YOSYSHQ_ROOT'] = str(tool_bin.parent) + os.sep
    sources = [(BASE / 'rtl' / name).resolve() for name in
               (BASE / 'rtl/files.f').read_text().splitlines() if name.strip()]
    results = []

    def execute(name, command):
        start = time.perf_counter()
        (build / (name + '.command.json')).write_text(json.dumps([str(arg) for arg in command], indent=2))
        # Supply a real stdin pipe: native Icarus can crash with an invalid
        # inherited Windows stdin handle in noninteractive host sessions.
        completed = subprocess.run([str(arg) for arg in command], cwd=build, env=env,
                                   input='', capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        (build / (name + '.log')).write_text(completed.stdout + completed.stderr, encoding='utf-8')
        if completed.returncode:
            raise RuntimeError(f'{name} failed with exit {completed.returncode}; see {build / (name + ".log")}\n' + completed.stdout[-2000:] + completed.stderr[-2000:])
        results.append({'check': name, 'status': 'PASS', 'seconds': round(time.perf_counter() - start, 3)})
        return completed.stdout

    for width in [8, 16, 32, 64]:
        executable = build / f'alu_w{width}.vvp'
        execute(f'compile_w{width}', [tool_bin / 'iverilog.exe', '-g2012', '-s', 'tb_alu',
                                    '-P', f'tb_alu.WIDTH={width}', '-o', executable,
                                    *sources, BASE / 'tb/tb_alu.sv'])
        output = execute(f'sim_w{width}', [tool_bin / 'vvp.exe', executable])
        match = re.search(r'PASS WIDTH=(\d+) transactions=(\d+) cancellation_tests=(\d+) cycles=(\d+)', output)
        if match is None:
            raise RuntimeError('Simulation exited without its PASS summary')
        results[-1].update(dict(zip(['width', 'transactions', 'cancellations', 'cycles'], map(int, match.groups()))))
        print(output.strip(), flush=True)

    execute('timing_demo', [tool_bin / 'vvp.exe', build / 'alu_w32.vvp', '+DEMO',
                            '+TRACE=timing_demo.csv', '+VCD=timing_demo.vcd'])
    # Elaborate the full hierarchy, convert sequential logic, and check connectivity.
    source_list = build / 'sources.f'
    source_list.write_text('\n'.join('"' + path.as_posix() + '"' for path in sources), encoding='utf-8')
    for width in [8, 16, 32, 64]:
        script = build / f'check_w{width}.ys'
        script.write_text(f'read_slang --single-unit --no-proc --best-effort-hierarchy --top alu_top -DSYNTHESIS -GWIDTH={width} -f {source_list.name}\n'
                          'hierarchy -check -top alu_top\nproc\nmemory_collect\ncheck -assert\nstat\n'
                          f'write_json "{(build / ("alu_w" + str(width) + ".json")).as_posix()}"\n', encoding='utf-8')
        execute(f'yosys_w{width}', [tool_bin / 'yosys.exe', '-s', script])
        netlist = json.loads((build / f'alu_w{width}.json').read_text(encoding='utf-8'))
        modules = netlist['modules']
        if len(modules['alu_top']['ports']['req_a_i']['bits']) != width:
            raise AssertionError('Elaborated data width does not match the requested parameter')
        if len(modules) < 7:
            raise AssertionError('The seven-module hierarchy was unexpectedly flattened')
        if any('latch' in cell['type'].lower() for module in modules.values()
               for cell in module.get('cells', {}).values()):
            raise AssertionError('Unexpected inferred latch')
        results[-1].update({'width': width, 'modules': len(modules), 'inferred_latches': 0})
        print(f'PASS structural check WIDTH={width}', flush=True)
    summary = {'design': 'alu_top', 'checks': results,
               'verified_widths': [8, 16, 32, 64], 'seed': '0x6d2b79f5',
               'total_transactions': sum(r.get('transactions', 0) for r in results),
               'total_cancellations': sum(r.get('cancellations', 0) for r in results)}
    summary['source_sha256'] = {
        path.relative_to(BASE).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [*sources, BASE / 'tb/tb_alu.sv']
    }
    (build / 'validation_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f'Validation complete: {summary["total_transactions"]} transactions; {summary["total_cancellations"]} cancellations.')


if __name__ == '__main__':
    main()
