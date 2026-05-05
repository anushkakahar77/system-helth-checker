# Linux System Health Checker
### Week 1 Project 1 — Cloud + DevOps Learning

A Bash + Python system health checker that collects CPU, memory, disk, and network info from a Linux server and generates a clean HTML report.

---

## What it does

- `health.sh` — Bash script that collects system metrics and prints a colour-coded terminal report
- `report.py` — Python script that calls health.sh, adds extra metrics, and generates a timestamped HTML report

---

## Files

```
project/
├── health.sh      # Bash health check script
├── report.py      # Python report generator
└── README.md      # This file
```

---

## How to run

**Step 1 — Make health.sh executable**
```bash
chmod +x health.sh
```

**Step 2 — Run health check in terminal**
```bash
./health.sh
```

**Step 3 — Generate HTML report**
```bash
python3 report.py
```

This creates a `report_YYYY-MM-DD_HH-MM-SS.html` file in the same folder. Open it in any browser.

---

## Automate with cron (run every hour)

```bash
crontab -e
```

Add this line:
```
0 * * * * /full/path/to/health.sh >> ~/health.log 2>&1
0 * * * * cd /full/path/to/project && python3 report.py
```

---

## Skills covered

- Linux CLI (df, free, ps, top, ping, uptime)
- Bash scripting (variables, loops, conditionals, colours)
- Python scripting (subprocess, file I/O, string formatting)
- Cron job scheduling
- Git version control

---

## Technologies

- Bash
- Python 3
- HTML/CSS (for report output)

---

*Built as part of a 4-month Cloud + DevOps learning roadmap*
