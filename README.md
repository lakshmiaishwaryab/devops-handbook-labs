# devops-handbook-labs
# ping_hosts.py

A small Python script that reads a list of host names from a YAML file, pings each one, and writes the results to a JSON report.

## Quick start

1. Create a `hosts.yaml` file in the same folder as the script:

   ```yaml
   hosts:
     - google.com
     - github.com
   ```

2. Run the script:

   ```bash
   python ping_hosts.py
   ```

   On macOS use `python3` if `python` doesn't work

3. See the results on screen:

   ```
   Pinging 4 host(s)...
     [UP  ] google.com                     14.6 ms
     [UP  ] github.com                     38.2 ms

   2/2 up. Report written to report.json
   ```

   The full results are saved in `report.json`.

---

Host names and IP addresses can be mixed. Blank entries and duplicates are skipped automatically, and the original order is kept.

---

## Options

| Option | Default | Description |
|---|---|---|
| `-i`, `--input` | `hosts.yaml` | YAML file to read hosts from |
| `-o`, `--output` | `report.json` | JSON file to write the report to |
| `-c`, `--count` | `2` | Number of pings sent to each host |
| `-t`, `--timeout` | `2` | Seconds to wait for each reply |
| `-w`, `--workers` | `10` | How many hosts to ping at the same time |
| `-h`, `--help` | | Show the help message |


| Field | Meaning |
|---|---|
| `generated_at` | When the check started, in UTC (ISO 8601 format) |
| `source_file` | The YAML file the hosts came from |
| `summary` | Count of total, up and down hosts |
| `host` | The host name or IP address |
| `reachable` | `true` if at least one reply came back |
| `packets_sent` | Pings sent to this host |
| `packets_received` | Replies received |
| `avg_latency_ms` | Average round-trip time in milliseconds, or `null` if there were no replies |
| `error` | Why the host is down (last line of the `ping` output), or `null` if it's up |

Results appear in the same order as the hosts in your YAML file.

---

## Using it from other Python code

The functions can be imported and reused:

```python
from ping_hosts import load_hosts, ping, build_report

hosts = load_hosts("hosts.yaml")
report = build_report(hosts, count=2, timeout=2)
print(report["summary"])

single = ping("google.com", count=1, timeout=2)
print(single["reachable"], single["avg_latency_ms"])
```
---

## Limitations

- Uses ICMP ping only. It does not check ports, websites or services.
- Latency is read from the system `ping` output, which is in English on most systems. On a computer set to another language, the script may not recognise the replies and can report a working host as DOWN.
- Each run overwrites the output file unless you give a new name with `-o`.
