"""Serve reports locally and save comments into the corresponding case folder."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit

from generate_test_plan import main as generate_reports

BASE = Path(__file__).resolve().parents[1]
LOCK = threading.Lock()


def comment_path(test_id):
    if not test_id or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-' for c in test_id):
        raise ValueError('Invalid test ID')
    folder = BASE / 'cases' / test_id
    if not (folder / f'{test_id}.json').is_file():
        raise ValueError('Unknown test ID')
    return folder / 'comments.json'


def open_rtl_workspace(test_id):
    case_file = comment_path(test_id).parent / f'{test_id}.json'
    case = json.loads(case_file.read_text(encoding='utf-8'))
    workspace = case['arguments']['rtl_workspace']
    if not isinstance(workspace, str) or not workspace.strip():
        raise ValueError('RTL workspace must be a nonempty path')
    folder = Path(workspace)
    if not folder.is_absolute():
        folder = BASE.parents[1] / folder
    folder = folder.resolve()
    if not folder.is_dir():
        raise ValueError(f'RTL workspace not found: {folder}')
    os.startfile(str(folder))


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return
        destination = None
        if path in ('/', '/ALL_TEST_REPORTS.html'):
            destination = '/reports/ALL_TEST_REPORTS.html'
        elif path.startswith('/cases/') and path.endswith('/TEST_PLAN.html'):
            test_id = path.split('/')[2]
            try:
                comment_path(test_id)
            except ValueError:
                self.send_error(404)
                return
            destination = f'/reports/{test_id}/TEST_PLAN.html'
        if destination:
            self.send_response(302)
            self.send_header('Location', destination)
            self.end_headers()
            return
        super().do_GET()

    def do_POST(self):
        if self.path not in ('/api/comments', '/api/open-rtl'):
            self.send_error(404)
            return
        # Same-origin browser requests only; the server binds to loopback.
        origin = self.headers.get('Origin')
        host = self.headers.get('Host', '')
        if host != f'127.0.0.1:{self.server.server_port}' or (
                origin is not None and origin != f'http://{host}'):
            self.send_error(403)
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 100000:
                raise ValueError('Invalid request size')
            data = json.loads(self.rfile.read(size))
            if self.path == '/api/open-rtl':
                open_rtl_workspace(data['test_id'])
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"opened": true}')
                return
            path = comment_path(data['test_id'])
            key, text = data['key'], data['text']
            if not isinstance(key, str) or not isinstance(text, str):
                raise ValueError('Comments must be text')
            with LOCK:
                comments = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
                comments[key] = text
                temporary = path.with_suffix('.tmp')
                temporary.write_text(json.dumps(comments, indent=2), encoding='utf-8')
                temporary.replace(path)
            payload = json.dumps({'saved': True}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except (ValueError, KeyError, OSError) as exc:
            self.send_error(400, str(exc))

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    if generate_reports(['--all']):
        parser.error('Report generation failed; fix the case errors above before starting the server')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=str(BASE)))
    print(f'Open http://127.0.0.1:{server.server_port}/reports/ALL_TEST_REPORTS.html', flush=True)
    print('Comments are saved in cases/TEST_ID/comments.json. Press Ctrl+C to stop.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
