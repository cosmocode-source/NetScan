"""
scanner/presets.py
------------------
Predefined port lists and service metadata.

Use these so users do not have to type port ranges manually.
SERVICE_DESCRIPTIONS provides human-readable labels for well-known ports.
"""

# ── Top 100 most commonly scanned ports (based on nmap frequency data) ──────
TOP_100_PORTS = sorted([
    21, 22, 23, 25, 53, 80, 110, 111, 135, 139,
    143, 443, 445, 993, 995, 1723, 3306, 3389, 5900, 8080,
    8443, 8888, 9090, 9200, 10000, 27017, 5432, 6379, 11211, 2049,
    514, 515, 548, 554, 587, 631, 636, 873, 902, 990,
    1080, 1194, 1433, 1521, 1723, 1883, 2121, 2375, 2376, 2483,
    3000, 3001, 4000, 4243, 4443, 4567, 4848, 5000, 5001, 5601,
    5672, 5984, 6000, 6443, 6666, 7000, 7001, 7080, 7443, 7474,
    7547, 8000, 8001, 8008, 8009, 8069, 8161, 8443, 8888, 9000,
    9042, 9100, 9200, 9300, 9418, 27017, 28017, 50000, 50070, 60010,
    102, 179, 389, 464, 500, 520, 623, 646, 853, 1900,
])

# ── Top 1000 most commonly scanned ports ────────────────────────────────────
TOP_1000_PORTS = sorted(list(set([
    # Includes TOP_100 plus additional well-known and registered ports
    *TOP_100_PORTS,
    1, 7, 9, 13, 17, 19, 20, 21, 22, 23, 24, 25, 26,
    37, 53, 79, 80, 81, 82, 83, 84, 85, 88, 106, 110, 111,
    113, 119, 135, 139, 143, 144, 179, 199, 389, 427, 443, 444,
    445, 465, 513, 514, 515, 543, 544, 548, 554, 587, 631, 646,
    873, 990, 993, 995, 1025, 1026, 1027, 1028, 1029, 1110, 1433,
    1720, 1723, 1755, 1900, 2000, 2001, 2049, 2121, 2717, 3000, 3128,
    3306, 3389, 3986, 4899, 5000, 5009, 5051, 5060, 5101, 5190, 5357,
    5432, 5631, 5666, 5800, 5900, 6000, 6001, 6646, 7070, 8000, 8008,
    8080, 8443, 8888, 9100, 9999, 10000, 32768, 49152, 49153, 49154,
    49155, 49156, 49157, 65535,
])))

# ── Common web/dev ports ─────────────────────────────────────────────────────
WEB_PORTS = sorted([
    80, 443, 8080, 8443, 8000, 8001, 8008, 8888,
    3000, 4000, 5000, 9000, 9090, 9200,
])

# ── Preset name → port list mapping ─────────────────────────────────────────
PRESETS = {
    "Custom":        None,
    "Top 100":       TOP_100_PORTS,
    "Top 1000":      TOP_1000_PORTS,
    "Common Web":    WEB_PORTS,
    "All Ports":     list(range(1, 65536)),
}

# ── Human-readable service descriptions for well-known ports ─────────────────
SERVICE_DESCRIPTIONS = {
    21:    "FTP — File Transfer Protocol",
    22:    "SSH — Secure Shell",
    23:    "Telnet — Unencrypted shell (insecure)",
    25:    "SMTP — Mail sending",
    53:    "DNS — Domain Name System",
    80:    "HTTP — Web server",
    110:   "POP3 — Mail retrieval",
    111:   "RPC — Remote Procedure Call",
    135:   "MSRPC — Microsoft RPC",
    139:   "NetBIOS — Windows file sharing",
    143:   "IMAP — Mail retrieval (modern)",
    443:   "HTTPS — Secure web server",
    445:   "SMB — Windows file/print sharing",
    465:   "SMTPS — Secure mail",
    514:   "Syslog — System logging",
    587:   "SMTP Submission — Mail client send",
    631:   "IPP — Internet Printing Protocol",
    636:   "LDAPS — Secure directory",
    993:   "IMAPS — Secure mail retrieval",
    995:   "POP3S — Secure mail retrieval",
    1080:  "SOCKS — Proxy protocol",
    1433:  "MSSQL — Microsoft SQL Server",
    1521:  "Oracle DB — Oracle database",
    1883:  "MQTT — IoT messaging",
    2049:  "NFS — Network File System",
    2375:  "Docker — Unencrypted API (dangerous)",
    2376:  "Docker — TLS API",
    3000:  "Dev server — Common (Node/React/Rails)",
    3306:  "MySQL — Database",
    3389:  "RDP — Remote Desktop",
    5000:  "Dev server / Flask / UPnP",
    5432:  "PostgreSQL — Database",
    5601:  "Kibana — Log dashboard",
    5900:  "VNC — Remote desktop",
    6379:  "Redis — In-memory database",
    6443:  "Kubernetes API — Cluster management",
    7001:  "WebLogic — Oracle app server",
    8080:  "HTTP-Alt — Web/proxy server",
    8443:  "HTTPS-Alt — Secure web alternate",
    8888:  "Jupyter Notebook / Dev server",
    9090:  "Prometheus / Cockpit",
    9200:  "Elasticsearch — Search database",
    9300:  "Elasticsearch — Cluster transport",
    10000: "Webmin — Admin panel",
    11211: "Memcached — Caching server",
    27017: "MongoDB — NoSQL database",
    28017: "MongoDB — Web interface",
    50000: "SAP — ERP system",
}

# ── Port category groupings (used for charts) ─────────────────────────────────
PORT_CATEGORIES = {
    "Web":           [80, 443, 8080, 8443, 8000, 8001, 8008, 8888, 9090],
    "Remote Access": [22, 23, 3389, 5900, 6000, 5800],
    "Database":      [1433, 1521, 3306, 5432, 6379, 9200, 9300, 11211, 27017, 28017],
    "Mail":          [25, 110, 143, 465, 587, 993, 995],
    "File Transfer": [20, 21, 445, 139, 2049, 873],
    "Infrastructure":[53, 67, 68, 123, 161, 162, 179, 514, 623, 1900],
}
