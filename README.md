# NetScan

A multithreaded TCP port scanner with a live GUI dashboard, built in pure Python.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square&logo=python)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=flat-square)
![Dependencies](https://img.shields.io/badge/Dependencies-matplotlib-orange?style=flat-square)

---

NetScan scans a host for open TCP ports using a thread pool. It shows live results as the scan runs — open ports, scan speed, estimated time remaining — and produces charts and exportable reports when it finishes.

Built with Python's standard library. The only external package is `matplotlib` for the analytics charts.

---

## What it looks like

```
+---------------------------------------------------------------+
|  NetScan          Multithreaded TCP Port Scanner              |
+---------------------------------------------------------------+
|  [ Scanner ] [ Analytics ] [ History ]                        |
+---------------------------------------------------------------+
|  Target [192.168.1.1]   Ports [1-1024]   [Top 100 v]         |
|  Threads [====] 150     Timeout [=] 1.0s                      |
|  [x] Grab banners   [ ] Show closed ports                     |
|                              [> START SCAN]  [= STOP]         |
+---------------------------------------------------------------+
|  Scanning 192.168.1.1 -- 1,024 ports                          |
|  [======================>        ] 74%  (757 / 1,024)         |
+---------------------------------------------------------------+
|  OPEN    CLOSED   FILTERED   SPEED    ETA      ELAPSED        |
|    4      748        5       312/s    0:06      0:18          |
+---------------------------------------------------------------+
|  PORT  PROTO   STATE     SERVICE    BANNER                    |
|   22   TCP     OPEN      ssh        SSH-2.0-OpenSSH_8.9       |  <- green
|   80   TCP     OPEN      http       HTTP/1.1 200 OK ...       |  <- green
|  443   TCP     OPEN      https      ...                       |  <- green
+---------------------------------------------------------------+
```

---

## Features

- **Threaded scanning** — runs up to 500 concurrent workers; scans 1,024 ports in under 5 seconds on a local network
- **Live results** — open ports appear in the table as they are found, not after the scan ends
- **Banner grabbing** — reads the greeting text from open ports (SSH version, HTTP headers, FTP welcome, etc.)
- **Preset port lists** — Top 100, Top 1000, Common Web, or type your own range
- **Filter and search** — filter results by state, search by service name or banner content
- **Analytics tab** — bar chart of open ports grouped by category, scan speed timeline
- **Export** — save results as TXT (nmap-style), JSON, or CSV
- **Scan history** — every completed scan is saved locally; view and browse past scans

---

## Setup

### Requirements

- Python 3.10 or newer
- Tkinter (included with Python on all platforms)
- matplotlib (for the analytics charts)

### Install

```bash
# Clone the repo
git clone https://github.com/cosmocode-source/NetScan.git
cd NetScan

# Install the one external dependency
pip install matplotlib
```

That is it. No virtual environment required, though you can use one if you prefer.

---

## How to run

### Launch the GUI

```bash
python main.py
```

### Test the engine without the GUI (optional)

```bash
python test_scan.py
```

This scans `127.0.0.1` on ports 1–1024 and prints open ports to the terminal.
Useful for verifying the scanner works before opening the GUI.

---

## How to use

### Step 1 — Enter a target

Type an IP address or hostname in the **Target Host** field.

```
127.0.0.1          # your own machine
192.168.1.1        # your router (common address)
scanme.nmap.org    # a public host that allows scanning
```

If you enter a hostname, NetScan resolves it to an IP before scanning and shows
the resolved address in the status bar.

### Step 2 — Choose ports

Either type a port range manually or pick a preset from the dropdown.

| What to type | What it scans |
|---|---|
| `80` | Just port 80 |
| `1-1024` | Ports 1 through 1024 (well-known ports) |
| `22,80,443` | Exactly those three ports |
| `1-100,443,8080` | A range plus specific extras |

Or select a **preset**:

| Preset | Ports |
|---|---|
| Top 100 | The 100 most commonly open ports |
| Top 1000 | A broader sweep of well-known services |
| Common Web | Web and API ports (80, 443, 8080, 8443, 3000, etc.) |
| All Ports | Full range 1–65535 (can take 1–15 minutes) |

### Step 3 — Adjust settings

- **Threads** — how many ports are scanned simultaneously. Higher = faster, but too high can overwhelm slower networks. Start at 150 for local networks.
- **Timeout** — how long to wait per port before marking it filtered. Use 0.3–0.5s for localhost, 1.0–2.0s for remote hosts.
- **Grab banners** — when checked, NetScan reads the first message a service sends after connecting. Adds a second or two per open port.
- **Show closed ports** — by default only open and filtered ports are shown. Check this to see everything.

### Step 4 — Start and read results

Click **START SCAN**. Results appear in the table as each port is scanned:

| Color | Meaning |
|---|---|
| Green | Open — a service is listening here |
| Amber | Filtered — no response (firewall probably blocking) |
| Muted grey | Closed — port exists but nothing is listening |

Right-click any row to copy the port number, `IP:port`, or banner text.

Click any column header to sort by that column.

### Step 5 — After the scan

A summary dialog shows open count, duration, and average speed.

Switch to the **Analytics** tab to see:
- A chart of open ports grouped by category (Web, Remote Access, Database, Mail, etc.)
- A speed timeline showing ports scanned per second over the scan duration

Use the **Export** buttons to save results:
- **TXT** — readable nmap-style report
- **JSON** — structured data for scripts or other tools
- **CSV** — open in Excel or Google Sheets

---

## Choosing the right settings

| Scanning | Threads | Timeout |
|---|---|---|
| Your own machine (localhost) | 300–500 | 0.3s |
| Device on your home network | 150–300 | 0.5s |
| Server on the internet | 50–100 | 1.0s |
| Slow or distant host | 20–50 | 2.0–5.0s |

Lower timeout = faster scans but more false "filtered" results on slow networks.
Higher thread count = faster scans but may trigger rate limiting on some hosts.

---

## Project layout

```
NetScan/
├── main.py            # Run this to open the app
├── test_scan.py       # CLI test — runs without the GUI
├── requirements.txt
├── LICENSE
│
├── scanner/           # Scanning logic — no GUI code here
│   ├── engine.py      # Thread pool, ScanResult, socket scanning
│   ├── banner.py      # Reads service greetings from open ports
│   ├── resolver.py    # Hostname/CIDR/port range parsing
│   ├── presets.py     # Port lists and service descriptions
│   ├── session.py     # Holds the state of one complete scan
│   └── stats.py       # Calculates speed, ETA, and counters
│
├── gui/               # Tkinter interface
│   ├── app.py         # Main window — assembles everything
│   ├── theme.py       # Colors, fonts, widget styles
│   └── widgets/
│       ├── scan_form.py      # Input form
│       ├── progress_bar.py   # Progress indicator
│       ├── stats_panel.py    # Live metric cards
│       ├── results_table.py  # Sortable, filterable results table
│       └── charts_panel.py   # Matplotlib charts
│
└── utils/
    ├── config.py      # All default values in one place
    ├── exceptions.py  # Typed errors for cleaner handling
    ├── exporter.py    # TXT / JSON / CSV writers
    └── logger.py      # Scan history (saved to scan_history.json)
```

---

## How it works under the hood

The scanner uses Python's `socket.connect_ex()` to attempt a TCP connection on each port:

- Returns `0` → port is **open**
- Returns an error code → port is **closed** (connection refused)
- Raises `socket.timeout` → port is **filtered** (firewall dropped the packet silently)

Worker threads read ports from a shared `queue.Queue` and write `ScanResult` objects to a second queue. The GUI reads that second queue every 80 milliseconds in batches and updates the table. This keeps the interface responsive at any scan speed — including fast localhost scans that can produce 500+ results per second.

Tkinter is not thread-safe, so worker threads never touch the UI directly. Everything goes through the queue.

---

## Legal notice

Only scan hosts you own or have explicit written permission to scan. Unauthorised port scanning may be illegal in your jurisdiction and against the terms of service of networks you do not own.

---

## License

MIT — see [LICENSE](LICENSE).
