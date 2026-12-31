#!/usr/bin/env python3
"""Safe Linux automation and testing toolkit."""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

SUSPICIOUS_PERMISSION_BITS = 0o002  # world-writable


def run_command(args: list[str]) -> str:
    try:
        result = subprocess.run(args, check=False, capture_output=True, text=True)
        return (result.stdout or result.stderr).strip()
    except FileNotFoundError:
        return f"Command not available: {args[0]}"


def health_report() -> str:
    lines = ["=== LINUX SYSTEM HEALTH ===", f"Generated: {dt.datetime.now().astimezone().isoformat()}"]
    lines.append(f"Hostname: {os.uname().nodename}")
    lines.append(f"Platform: {os.uname().sysname} {os.uname().release}")

    load = getattr(os, "getloadavg", None)
    if load:
        lines.append("Load average (1/5/15 min): " + ", ".join(f"{x:.2f}" for x in load()))

    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        data = {}
        for line in meminfo.read_text(errors="replace").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0].endswith(":"):
                try:
                    data[parts[0][:-1]] = int(parts[1]) * 1024
                except ValueError:
                    pass
        total, available = data.get("MemTotal"), data.get("MemAvailable")
        if total and available is not None:
            used = total - available
            lines.append(f"Memory: {used / 1024**3:.2f} GiB used / {total / 1024**3:.2f} GiB total ({used / total:.0%})")
    else:
        lines.append("Memory: /proc/meminfo unavailable")

    lines.append("Disk usage:")
    for part in ("/", str(Path.home())):
        try:
            usage = shutil.disk_usage(part)
            lines.append(f"  {part}: {usage.used / 1024**3:.1f} GiB used / {usage.total / 1024**3:.1f} GiB total ({usage.used / usage.total:.0%})")
        except OSError as exc:
            lines.append(f"  {part}: unavailable ({exc})")

    lines.append("Uptime: " + (run_command(["uptime", "-p"]) or "unavailable"))
    return "\n".join(lines)


def permission_audit(path: Path) -> tuple[list[str], int]:
    if not path.exists() or not path.is_dir():
        raise ValueError(f"Not a directory: {path}")
    findings = []
    checked = 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for name in dirs + files:
            target = Path(root) / name
            try:
                mode = target.lstat().st_mode
                checked += 1
                if mode & SUSPICIOUS_PERMISSION_BITS:
                    findings.append(f"WORLD-WRITABLE: {target}")
            except OSError as exc:
                findings.append(f"UNREADABLE: {target} ({exc})")
    return findings, checked


def scan_logs(path: Path, limit: int = 200) -> tuple[list[str], int]:
    if not path.exists():
        raise ValueError(f"Path does not exist: {path}")
    terms = ("error", "failed", "warning", "critical", "exception")
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    matches = []
    scanned = 0
    for file in files:
        if scanned >= limit:
            break
        try:
            # Skip likely binary files and cap each file to 2 MiB.
            raw = file.read_bytes()[:2 * 1024 * 1024]
            if b"\x00" in raw[:4096]:
                continue
            scanned += 1
            for line_no, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), 1):
                low = line.lower()
                if any(term in low for term in terms):
                    matches.append(f"{file}:{line_no}: {line[:240]}")
        except (PermissionError, OSError):
            continue
    return matches, scanned


def create_backup(source: Path, destination: Path) -> Path:
    source = source.expanduser().resolve()
    destination = destination.expanduser().resolve()
    if not source.exists():
        raise ValueError(f"Source does not exist: {source}")
    if source == destination or destination in source.parents:
        raise ValueError("Destination must not be the source itself or inside the source.")
    destination.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    archive = destination / f"{source.name or 'root'}_backup_{stamp}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(source, arcname=source.name or "root")
    return archive


def run_tests() -> int:
    print("=== BUILT-IN AUTOMATION TESTS ===")
    passed = failed = 0

    def check(name, condition, detail=""):
        nonlocal passed, failed
        if condition:
            passed += 1
            print(f"PASS: {name}")
        else:
            failed += 1
            print(f"FAIL: {name}" + (f" — {detail}" if detail else ""))

    check("Health report returns content", "LINUX SYSTEM HEALTH" in health_report())
    with tempfile.TemporaryDirectory(prefix="linux-auto-test-") as tmp:
        base = Path(tmp)
        sample = base / "sample.log"
        sample.write_text("INFO service started\nERROR test failure\n", encoding="utf-8")
        matches, count = scan_logs(sample)
        check("Log scanner detects ERROR", count == 1 and any("ERROR" in x for x in matches))
        folder = base / "folder"
        folder.mkdir()
        (folder / "note.txt").write_text("backup me", encoding="utf-8")
        archive = create_backup(folder, base / "backups")
        check("Backup archive created", archive.exists() and archive.stat().st_size > 0)
        findings, checked = permission_audit(folder)
        check("Permission audit inspects files", checked >= 1)
    print(f"\nResult: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Linux Automation Testing Toolkit")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("health", help="Show system health information")
    audit = sub.add_parser("audit", help="Report world-writable files and directories")
    audit.add_argument("--path", type=Path, required=True)
    logs = sub.add_parser("scan-logs", help="Scan text logs for common issue keywords")
    logs.add_argument("--path", type=Path, required=True)
    logs.add_argument("--limit", type=int, default=200, help="Maximum number of files to inspect")
    backup = sub.add_parser("backup", help="Create a timestamped tar.gz backup")
    backup.add_argument("--source", type=Path, required=True)
    backup.add_argument("--destination", type=Path, required=True)
    sub.add_parser("test", help="Run built-in tests")
    args = parser.parse_args()

    try:
        if args.command == "health":
            print(health_report())
        elif args.command == "audit":
            findings, checked = permission_audit(args.path.expanduser())
            print(f"Checked {checked} entries under {args.path}")
            print(f"Findings: {len(findings)}")
            print("\n".join(findings) if findings else "No world-writable entries found.")
            print("Read-only audit: no permissions were changed.")
        elif args.command == "scan-logs":
            if args.limit < 1:
                raise ValueError("--limit must be at least 1")
            matches, scanned = scan_logs(args.path.expanduser(), args.limit)
            print(f"Scanned {scanned} readable text file(s); matched {len(matches)} line(s).")
            print("\n".join(matches) if matches else "No matching issue keywords found.")
        elif args.command == "backup":
            archive = create_backup(args.source, args.destination)
            print(f"Backup created: {archive}")
        elif args.command == "test":
            return run_tests()
    except (ValueError, OSError, tarfile.TarError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
