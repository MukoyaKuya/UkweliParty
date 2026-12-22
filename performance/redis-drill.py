"""Exercise only the isolated Phase 11 preview and restore its Redis service."""

import subprocess
from http.client import HTTPConnection
from time import sleep


def check(expected):
    for path, status in zip(("/ping/", "/ready/", "/"), expected, strict=True):
        conn = HTTPConnection("127.0.0.1", 18964, timeout=10)
        try:
            conn.request("GET", path, headers={"X-Forwarded-Proto": "https"})
            response = conn.getresponse()
            print(path, response.status)
            if response.status != status:
                raise RuntimeError(f"{path} expected {status}")
            if status == 503 and "no-store" not in response.getheader("Cache-Control", ""):
                raise RuntimeError("Unavailable response can be cached")
        finally:
            conn.close()


if __name__ == "__main__":
    check((200, 200, 200))
    try:
        subprocess.run(["docker", "stop", "ukweli-phase11-redis"], check=True)
        check((200, 503, 503))
    finally:
        subprocess.run(["docker", "start", "ukweli-phase11-redis"], check=True)
    sleep(2)
    check((200, 200, 200))
