#!/usr/bin/env python3
"""
Ping every host listed in a YAML file and write the results to a JSON report.

Usage:
    python ping_hosts.py                      # reads hosts.yaml, writes report.json
    python ping_hosts.py -i myhosts.yaml -o out.json -c 3 -t 2

YAML format (either works):
    hosts:
      - google.com
      - 8.8.8.8
or simply:
    - google.com
    - 8.8.8.8
"""

import argparse
import json
import platform
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is missing. Install it with:  pip install pyyaml")


# Matches "time=12.3 ms", "time=12ms" and Windows' "time<1ms"
TIME_RE = re.compile(r"time[=<]\s*([\d.]+)\s*ms", re.IGNORECASE)


def load_hosts(path):
    """Read the YAML file and return a clean list of host names."""
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    data = data.get("hosts", [])

    # Strip blanks and duplicates while keeping the original order
    hosts = []
    for h in data:
        h = str(h).strip()
        if h and h not in hosts:
            hosts.append(h)
    return hosts


def build_ping_command(host, count, timeout):
    if platform.system().lower() == "darwin":
        # macOS: -W is in milliseconds
        return ["ping", "-c", str(count), "-W", str(timeout * 1000), host]
    # Linux: -W is in seconds
    return ["ping", "-c", str(count), "-W", str(timeout), host]


def ping(host, count, timeout):
    """Ping one host and return a dictionary describing the result."""
    cmd = build_ping_command(host, count, timeout)
    result = {
        "host": host,
        "reachable": False,
        "packets_sent": count,
        "packets_received": 0,
        "avg_latency_ms": None,
        "error": None,
    }
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=count * (timeout + 1) + 5,  # hard stop so nothing hangs
        )
    except FileNotFoundError:
        result["error"] = "ping command not found on this system"
        return result
    except subprocess.TimeoutExpired:
        result["error"] = "ping timed out"
        return result

    times = [float(t) for t in TIME_RE.findall(proc.stdout)]
    result["packets_received"] = len(times)
    if times:
        result["avg_latency_ms"] = round(sum(times) / len(times), 2)

    # Windows can return 0 for "destination unreachable", so also require a reply time
    result["reachable"] = proc.returncode == 0 and len(times) > 0

    if not result["reachable"]:
        msg = (proc.stderr or proc.stdout).strip().splitlines()
        result["error"] = msg[-1] if msg else f"ping exited with code {proc.returncode}"
    return result


def main():
    parser = argparse.ArgumentParser(description="Ping hosts from a YAML file and write a JSON report.")
    parser.add_argument("-i", "--input", default="hosts.yaml", help="YAML file with hosts (default: hosts.yaml)")
    parser.add_argument("-o", "--output", default="report.json", help="JSON report to write (default: report.json)")
    parser.add_argument("-c", "--count", type=int, default=2, help="pings per host (default: 2)")
    parser.add_argument("-t", "--timeout", type=int, default=2, help="seconds to wait per reply (default: 2)")
    parser.add_argument("-w", "--workers", type=int, default=10, help="hosts to ping at the same time (default: 10)")
    args = parser.parse_args()

    hosts = load_hosts(args.input)
    if not hosts:
        sys.exit(f"No hosts found in {args.input}")

    print(f"Pinging {len(hosts)} host(s)...")
    started = datetime.now(timezone.utc)

    # Ping several hosts in parallel; map() keeps results in the same order as the input
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda h: ping(h, args.count, args.timeout), hosts))

    for r in results:
        status = "UP  " if r["reachable"] else "DOWN"
        latency = f"{r['avg_latency_ms']} ms" if r["avg_latency_ms"] is not None else "-"
        print(f"  [{status}] {r['host']:<30} {latency}")

    up = sum(r["reachable"] for r in results)
    report = {
        "generated_at": started.isoformat(),
        "source_file": args.input,
        "summary": {"total": len(results), "up": up, "down": len(results) - up},
        "results": results,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\n{up}/{len(results)} up. Report written to {args.output}")


if __name__ == "__main__":
    main()