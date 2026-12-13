#!/usr/bin/env python3
"""本地 Unity 7 WebGL 静态测试服（自动补齐 .wasm / .br / .gz 响应头，零第三方依赖）。"""
import http.server
import os
import pathlib
import socketserver
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "client" / "Builds" / "WebGL"


class UnityWebGLHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        path = self.path.split("?", 1)[0].lower()
        if path.endswith(".br"):
            self.send_header("Content-Encoding", "br")
        elif path.endswith(".gz"):
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "credentialless")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def guess_type(self, path):
        low = path.lower()
        for suf in (".br", ".gz"):
            if low.endswith(suf):
                low = low[: -len(suf)]
                break
        if low.endswith(".wasm"):
            return "application/wasm"
        if low.endswith(".js"):
            return "application/javascript; charset=utf-8"
        if low.endswith(".data") or low.endswith(".symbols.json"):
            return "application/octet-stream"
        return super().guess_type(low)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18088
    web_dir = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else DEFAULT_DIR
    if not (web_dir / "index.html").is_file():
        print(f"[serve_webgl] index.html not found under {web_dir}", file=sys.stderr)
        sys.exit(1)
    os.chdir(web_dir)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), UnityWebGLHandler) as httpd:
        print(f"[serve_webgl] Serving {web_dir} at http://127.0.0.1:{port}/", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
