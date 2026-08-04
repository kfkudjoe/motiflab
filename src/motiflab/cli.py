"""motiflab CLI — list · doctor · test · build · run · smoke-one."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from motiflab import __version__
from motiflab.paths import demos_dir, repo_root
from motiflab.registry import discover_demo_dirs, doctor_issues, load_registry


def cmd_list(verbose: bool = False) -> int:
    reg = load_registry()
    disk = discover_demo_dirs()
    if not disk and not reg:
        print("(no demos yet — chassis only)")
        return 0
    ids = sorted(set(disk) | set(reg.keys()))
    for demo_id in ids:
        meta = reg.get(demo_id)
        on_disk = demo_id in disk
        if verbose and meta:
            print(
                f"{demo_id}\tband={meta.band}\tcat_ood={meta.cat_ood}\t"
                f"smoke={meta.smoke}\tdisk={on_disk}\t{meta.intent}"
            )
        else:
            mark = "" if on_disk else " (registry-only)"
            print(f"{demo_id}{mark}")
    return 0


def cmd_doctor() -> int:
    issues = doctor_issues()
    if issues:
        for i in issues:
            print(f"doctor: FAIL · {i}", file=sys.stderr)
        return 1
    print("doctor: OK")
    print(f"version: {__version__}")
    print(f"demos_on_disk: {len(discover_demo_dirs())}")
    print(f"registry_entries: {len(load_registry())}")
    return 0


def cmd_test(demo: str | None) -> int:
    root = repo_root()
    if demo:
        d = demos_dir() / demo
        if not d.is_dir():
            print(f"unknown demo: {demo}", file=sys.stderr)
            return 2
        return subprocess.call([sys.executable, "-m", "pytest", str(d / "tests"), "-q"], cwd=root)
    return subprocess.call([sys.executable, "-m", "pytest", "tests", "-q"], cwd=root)


def cmd_build(demo: str) -> int:
    d = demos_dir() / demo
    if not d.is_dir():
        print(f"unknown demo: {demo}", file=sys.stderr)
        return 2
    dockerfile = d / "Dockerfile"
    if not dockerfile.is_file():
        print(f"missing Dockerfile: {demo}", file=sys.stderr)
        return 2
    tag = f"motiflab-{demo}:local"
    return subprocess.call(["docker", "build", "-t", tag, str(d)], cwd=repo_root())


def cmd_run(demo: str, extra: list[str]) -> int:
    d = demos_dir() / demo
    if not d.is_dir():
        print(f"unknown demo: {demo}", file=sys.stderr)
        return 2
    tag = f"motiflab-{demo}:local"
    # build-if-needed is caller's choice; try run, build on miss optional
    cmd = ["docker", "run", "--rm", tag, *extra]
    rc = subprocess.call(cmd)
    if rc != 0:
        # try build then run once
        brc = cmd_build(demo)
        if brc != 0:
            return brc
        return subprocess.call(["docker", "run", "--rm", tag, *extra])
    return rc


def cmd_smoke_one(demo: str) -> int:
    trc = cmd_test(demo)
    if trc != 0:
        return trc
    brc = cmd_build(demo)
    if brc != 0:
        return brc
    return cmd_run(demo, [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="motiflab", description="Design-pattern demo monorepo CLI")
    parser.add_argument("--version", action="version", version=f"motiflab {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="list demo ids")
    p_list.add_argument("-v", "--verbose", action="store_true")

    sub.add_parser("doctor", help="registry/disk coherence")

    p_test = sub.add_parser("test", help="pytest meta or one demo")
    p_test.add_argument("--demo", default=None)

    p_build = sub.add_parser("build", help="docker build one demo")
    p_build.add_argument("demo")

    p_run = sub.add_parser("run", help="docker run one demo")
    p_run.add_argument("demo")
    p_run.add_argument("extra", nargs="*", default=[])

    p_smoke = sub.add_parser("smoke-one", help="test + build + run one demo")
    p_smoke.add_argument("demo")

    args = parser.parse_args(argv)
    if args.cmd == "list":
        return cmd_list(verbose=args.verbose)
    if args.cmd == "doctor":
        return cmd_doctor()
    if args.cmd == "test":
        return cmd_test(args.demo)
    if args.cmd == "build":
        return cmd_build(args.demo)
    if args.cmd == "run":
        return cmd_run(args.demo, list(args.extra))
    if args.cmd == "smoke-one":
        return cmd_smoke_one(args.demo)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
