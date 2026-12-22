"""Check a clean Git checkout or export its committed release source."""

import argparse
import subprocess
from pathlib import Path


def git_output(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="New tar file to create")
    args = parser.parse_args()

    if git_output("status", "--porcelain", "--untracked-files=normal"):
        print("Release requires a clean checkout. Commit or set aside changes first.")
        return 1

    commit = git_output("rev-parse", "HEAD")
    print(f"Release commit {commit}")
    if args.archive:
        try:
            with args.archive.open("xb") as output:
                subprocess.run(
                    ["git", "archive", "--format=tar", commit],
                    stdout=output,
                    check=True,
                )
        except FileExistsError:
            print("Archive already exists. Choose a new path.")
            return 1
        print(f"Created {args.archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
