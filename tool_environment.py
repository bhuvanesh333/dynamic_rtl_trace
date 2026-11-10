"""Activate the installed OSS CAD Suite for tool child processes."""
from functools import lru_cache
import os
from pathlib import Path
import subprocess


_MARKER = '__RTL_TRACE_SUITE_ENVIRONMENT__'


def tool_environment(executable):
    """Return an independent environment dict; activate each Windows suite once.

    Standalone tools without a sibling suite environment.bat, and non-Windows
    tools, inherit the caller's environment. No suite variables are synthesized.
    """
    if os.name != 'nt':
        return os.environ.copy()
    suite = Path(executable).resolve().parent.parent
    if not (suite / 'environment.bat').is_file():
        return os.environ.copy()
    return dict(_activate_suite(str(suite)))


@lru_cache(maxsize=None)
def _activate_suite(suite):
    # environment.bat skips root detection when YOSYSHQ_ROOT is already set.
    # Let this installation discover its own root, even after another activation.
    inherited = {key: value for key, value in os.environ.items()
                 if key.upper() != 'YOSYSHQ_ROOT'}
    cmd = inherited.get('COMSPEC') or inherited.get('ComSpec')
    if not cmd:
        cmd = str(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'cmd.exe')
    # No configured path is interpolated into shell code. cwd locates the batch
    # file safely even when the installation path contains shell metacharacters.
    # Batch/tool chatter stays on stderr; CMD /u makes echo/set output UTF-16LE.
    result = subprocess.run(
        [cmd, '/d', '/u', '/c',
         f'call environment.bat 1>&2 && echo {_MARKER} && set'],
        cwd=suite, env=inherited, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=60, check=False,
    )
    if result.returncode:
        raise RuntimeError(f'OSS CAD Suite activation failed (exit {result.returncode}): '
                           f'{Path(suite) / "environment.bat"}')
    return _parse_environment(result.stdout, suite)


def _parse_environment(output, suite):
    text = output.decode('utf-16-le')
    marker = text.rfind(_MARKER)
    if marker < 0:
        raise RuntimeError(f'No environment returned by {Path(suite) / "environment.bat"}')
    lines = text[marker + len(_MARKER):].splitlines()
    environment = {}
    for line in lines:
        key, separator, value = line.partition('=')
        # CMD's hidden =C: current-directory entries are not subprocess env keys.
        if separator and key:
            environment[key.upper()] = value
    root = environment.get('YOSYSHQ_ROOT')
    if not root or Path(root).resolve() != Path(suite).resolve() or not environment.get('PATH'):
        raise RuntimeError(f'Invalid OSS CAD Suite environment returned by '
                           f'{Path(suite) / "environment.bat"}')
    # Cache immutable pairs, never a mutable dict shared between callers.
    return tuple(environment.items())
