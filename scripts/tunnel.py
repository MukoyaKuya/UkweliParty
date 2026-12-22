"""Start a Cloudflare preview with public images, exact host and CSRF configuration."""

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--port", type=int, default=0, help="Local port, or 0 for automatic selection"
    )
    args = parser.parse_args()
    executable = shutil.which("cloudflared")
    if not executable:
        raise SystemExit("Install cloudflared and add it to PATH.")
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", args.port))
        except (OSError, OverflowError) as error:
            parser.error(f"Cannot bind port {args.port}: {error}")
        port = listener.getsockname()[1]
    server = None
    tunnel = subprocess.Popen(
        [executable, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        for line in tunnel.stdout:
            print(line.rstrip(), flush=True)
            match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if match and server is None:
                origin = match.group()
                server = subprocess.Popen(
                    [
                        sys.executable,
                        "manage.py",
                        "runserver",
                        f"127.0.0.1:{port}",
                        "--settings=config.preview_settings",
                        "--noreload",
                        "--insecure",
                    ],
                    cwd=ROOT,
                    env={**os.environ, "PREVIEW_ORIGIN": origin},
                )
                print(f"Preview URL: {origin}", flush=True)
            if server is not None and server.poll() is not None:
                raise SystemExit(
                    "Preview server stopped. Check the startup error above."
                )
        raise SystemExit("Cloudflare tunnel stopped.")
    except KeyboardInterrupt:
        pass
    finally:
        for process in (server, tunnel):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
