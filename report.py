#!/usr/bin/env python3

# ============================================================
# report.py — System Health Report Generator
# Week 1 Project 1 | Cloud + DevOps Learning
# ============================================================
# What this does:
#   1. Calls health.sh to collect system data
#   2. Parses the raw output
#   3. Generates a clean HTML report file
#   4. Saves it as report_YYYY-MM-DD_HH-MM-SS.html
#
# Usage:
#   python3 report.py
#   python3 report.py --output /var/reports/
# ============================================================

import subprocess
import datetime
import os
import sys
import socket
import platform

# ============================================================
# STEP 1 — Run health.sh and capture output
# ============================================================

def run_health_check():
    """Run health.sh and return its output as a string."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    script_path = os.path.join(script_dir, "health.sh")

    if not os.path.exists(script_path):
        print(f"ERROR: health.sh not found at {script_path}")
        print("Make sure health.sh is in the same folder as report.py")
        sys.exit(1)

    # Make sure health.sh is executable
    os.chmod(script_path, 0o755)

    print("Running health check...")
    try:
        result = subprocess.run(
            ["bash", script_path],
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return "ERROR: health.sh timed out after 30 seconds"
    except Exception as e:
        return f"ERROR running health.sh: {str(e)}"


# ============================================================
# STEP 2 — Collect extra system data directly from Python
# ============================================================

def get_system_data():
    """Collect system metrics directly using Python."""
    data = {}

    # Hostname and OS
    data["hostname"] = socket.gethostname()
    data["os"] = platform.system() + " " + platform.release()
    data["python_version"] = platform.python_version()
    data["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data["date"] = datetime.datetime.now().strftime("%A, %d %B %Y")

    # CPU info
    try:
        result = subprocess.run(["nproc"], capture_output=True, text=True)
        data["cpu_cores"] = result.stdout.strip()
    except Exception:
        data["cpu_cores"] = "N/A"

    # Memory from /proc/meminfo
    try:
        with open("/proc/meminfo") as f:
            meminfo = f.read()
        mem_total = int([l for l in meminfo.split("\n") if "MemTotal" in l][0].split()[1])
        mem_available = int([l for l in meminfo.split("\n") if "MemAvailable" in l][0].split()[1])
        mem_used = mem_total - mem_available
        data["mem_total_mb"] = round(mem_total / 1024)
        data["mem_used_mb"] = round(mem_used / 1024)
        data["mem_free_mb"] = round(mem_available / 1024)
        data["mem_percent"] = round(mem_used / mem_total * 100)
    except Exception:
        data["mem_total_mb"] = "N/A"
        data["mem_used_mb"] = "N/A"
        data["mem_free_mb"] = "N/A"
        data["mem_percent"] = 0

    # Disk info
    try:
        result = subprocess.run(
            ["df", "-h", "/"],
            capture_output=True, text=True
        )
        lines = result.stdout.strip().split("\n")
        if len(lines) >= 2:
            parts = lines[1].split()
            data["disk_total"] = parts[1]
            data["disk_used"] = parts[2]
            data["disk_free"] = parts[3]
            data["disk_percent"] = int(parts[4].replace("%", ""))
        else:
            data["disk_total"] = data["disk_used"] = data["disk_free"] = "N/A"
            data["disk_percent"] = 0
    except Exception:
        data["disk_total"] = data["disk_used"] = data["disk_free"] = "N/A"
        data["disk_percent"] = 0

    # Uptime
    try:
        result = subprocess.run(["uptime", "-p"], capture_output=True, text=True)
        data["uptime"] = result.stdout.strip()
    except Exception:
        data["uptime"] = "N/A"

    # Internet connectivity
    try:
        result = subprocess.run(
            ["ping", "-c", "1", "-W", "2", "8.8.8.8"],
            capture_output=True
        )
        data["internet"] = "Connected" if result.returncode == 0 else "No connection"
    except Exception:
        data["internet"] = "Unknown"

    return data


# ============================================================
# STEP 3 — Color helpers based on thresholds
# ============================================================

def status_color(value, warning=60, danger=80):
    """Return a CSS class based on value thresholds."""
    if isinstance(value, (int, float)):
        if value >= danger:
            return "danger"
        elif value >= warning:
            return "warning"
        else:
            return "good"
    return "neutral"


def status_label(value, warning=60, danger=80):
    """Return a status label."""
    if isinstance(value, (int, float)):
        if value >= danger:
            return "High"
        elif value >= warning:
            return "Moderate"
        else:
            return "Normal"
    return ""


# ============================================================
# STEP 4 — Generate HTML report
# ============================================================

def generate_html_report(raw_output, data):
    """Build the full HTML report string."""

    mem_color = status_color(data.get("mem_percent", 0))
    disk_color = status_color(data.get("disk_percent", 0))
    mem_label = status_label(data.get("mem_percent", 0))
    disk_label = status_label(data.get("disk_percent", 0))

    # Clean the raw bash output for HTML display (strip ANSI color codes)
    import re
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    clean_output = ansi_escape.sub('', raw_output)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>System Health Report — {data['hostname']}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: #f5f5f5;
      color: #333;
      padding: 2rem 1rem;
    }}
    .container {{ max-width: 900px; margin: 0 auto; }}
    .header {{
      background: #1a1a2e;
      color: white;
      border-radius: 12px;
      padding: 1.5rem 2rem;
      margin-bottom: 1.5rem;
    }}
    .header h1 {{ font-size: 22px; font-weight: 600; margin-bottom: 4px; }}
    .header p {{ font-size: 13px; opacity: 0.7; }}
    .metrics-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
      margin-bottom: 1.5rem;
    }}
    .metric-card {{
      background: white;
      border-radius: 10px;
      padding: 1.2rem;
      border: 1px solid #e8e8e8;
    }}
    .metric-label {{
      font-size: 12px;
      color: #888;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 6px;
    }}
    .metric-value {{
      font-size: 26px;
      font-weight: 600;
      margin-bottom: 4px;
    }}
    .metric-sub {{
      font-size: 12px;
      color: #888;
    }}
    .progress-bar {{
      height: 6px;
      background: #f0f0f0;
      border-radius: 3px;
      margin-top: 10px;
      overflow: hidden;
    }}
    .progress-fill {{
      height: 100%;
      border-radius: 3px;
      transition: width 0.3s;
    }}
    .good {{ color: #16a34a; }}
    .good .progress-fill {{ background: #16a34a; }}
    .warning {{ color: #ca8a04; }}
    .warning .progress-fill {{ background: #ca8a04; }}
    .danger {{ color: #dc2626; }}
    .danger .progress-fill {{ background: #dc2626; }}
    .section {{
      background: white;
      border-radius: 10px;
      border: 1px solid #e8e8e8;
      margin-bottom: 1.2rem;
      overflow: hidden;
    }}
    .section-header {{
      padding: 12px 20px;
      background: #fafafa;
      border-bottom: 1px solid #eee;
      font-size: 13px;
      font-weight: 600;
      color: #555;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .section-body {{ padding: 0; }}
    .raw-output {{
      font-family: 'Courier New', monospace;
      font-size: 12px;
      background: #1a1a2e;
      color: #a8ff78;
      padding: 1.5rem;
      white-space: pre-wrap;
      word-wrap: break-word;
      line-height: 1.6;
      border-radius: 0 0 10px 10px;
    }}
    .info-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0;
    }}
    .info-row {{
      display: flex;
      padding: 10px 20px;
      border-bottom: 1px solid #f0f0f0;
      font-size: 13px;
    }}
    .info-row:last-child {{ border-bottom: none; }}
    .info-key {{ color: #888; min-width: 130px; }}
    .info-val {{ color: #333; font-weight: 500; }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 20px;
      font-size: 11px;
      font-weight: 500;
    }}
    .badge-good {{ background: #dcfce7; color: #16a34a; }}
    .badge-warning {{ background: #fef9c3; color: #ca8a04; }}
    .badge-danger {{ background: #fee2e2; color: #dc2626; }}
    .footer {{
      text-align: center;
      font-size: 12px;
      color: #aaa;
      margin-top: 1.5rem;
    }}
  </style>
</head>
<body>
<div class="container">

  <div class="header">
    <h1>System Health Report</h1>
    <p>Host: {data['hostname']} &nbsp;|&nbsp; {data['date']} &nbsp;|&nbsp; {data['timestamp']}</p>
  </div>

  <!-- Metric Cards -->
  <div class="metrics-grid">

    <div class="metric-card {mem_color}">
      <div class="metric-label">Memory usage</div>
      <div class="metric-value">{data.get('mem_percent', 'N/A')}%</div>
      <div class="metric-sub">{data.get('mem_used_mb', '?')} MB used of {data.get('mem_total_mb', '?')} MB
        &nbsp;<span class="badge badge-{mem_color}">{mem_label}</span>
      </div>
      <div class="progress-bar">
        <div class="progress-fill" style="width:{min(data.get('mem_percent', 0), 100)}%"></div>
      </div>
    </div>

    <div class="metric-card {disk_color}">
      <div class="metric-label">Disk usage ( / )</div>
      <div class="metric-value">{data.get('disk_percent', 'N/A')}%</div>
      <div class="metric-sub">{data.get('disk_used', '?')} used of {data.get('disk_total', '?')}
        &nbsp;<span class="badge badge-{disk_color}">{disk_label}</span>
      </div>
      <div class="progress-bar">
        <div class="progress-fill" style="width:{min(data.get('disk_percent', 0), 100)}%"></div>
      </div>
    </div>

    <div class="metric-card">
      <div class="metric-label">Memory free</div>
      <div class="metric-value" style="color:#1a1a2e;">{data.get('mem_free_mb', 'N/A')} MB</div>
      <div class="metric-sub">Available for new processes</div>
    </div>

    <div class="metric-card">
      <div class="metric-label">Disk free</div>
      <div class="metric-value" style="color:#1a1a2e;">{data.get('disk_free', 'N/A')}</div>
      <div class="metric-sub">Free on root partition</div>
    </div>

  </div>

  <!-- System Info -->
  <div class="section">
    <div class="section-header">System information</div>
    <div class="section-body">
      <div class="info-grid">
        <div class="info-row"><span class="info-key">Hostname</span><span class="info-val">{data.get('hostname', 'N/A')}</span></div>
        <div class="info-row"><span class="info-key">OS</span><span class="info-val">{data.get('os', 'N/A')}</span></div>
        <div class="info-row"><span class="info-key">CPU Cores</span><span class="info-val">{data.get('cpu_cores', 'N/A')}</span></div>
        <div class="info-row"><span class="info-key">Python version</span><span class="info-val">{data.get('python_version', 'N/A')}</span></div>
        <div class="info-row"><span class="info-key">Uptime</span><span class="info-val">{data.get('uptime', 'N/A')}</span></div>
        <div class="info-row"><span class="info-key">Internet</span>
          <span class="info-val">
            {'<span class="badge badge-good">Connected</span>' if data.get('internet') == 'Connected' else '<span class="badge badge-danger">No connection</span>'}
          </span>
        </div>
      </div>
    </div>
  </div>

  <!-- Raw Terminal Output -->
  <div class="section">
    <div class="section-header">Full terminal output (health.sh)</div>
    <div class="section-body">
      <div class="raw-output">{clean_output}</div>
    </div>
  </div>

  <div class="footer">
    Generated by report.py &nbsp;|&nbsp; Week 1 Project 1 &nbsp;|&nbsp; Cloud + DevOps Learning Journey
  </div>

</div>
</body>
</html>"""

    return html


# ============================================================
# STEP 5 — Save the report
# ============================================================

def save_report(html_content, output_dir=None):
    """Save the HTML report to a file."""
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))

    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"report_{timestamp}.html"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)

    return filepath


# ============================================================
# MAIN — Tie everything together
# ============================================================

def main():
    # Check for custom output directory argument
    output_dir = None
    if len(sys.argv) > 2 and sys.argv[1] == "--output":
        output_dir = sys.argv[2]

    print("=" * 50)
    print("  System Health Report Generator")
    print("  Week 1 Project 1 — Cloud + DevOps")
    print("=" * 50)

    # Step 1: Run health.sh
    raw_output = run_health_check()
    print("Health check complete.")

    # Step 2: Collect Python system data
    print("Collecting system metrics...")
    data = get_system_data()

    # Step 3: Print summary to terminal
    print()
    print(f"  Hostname : {data['hostname']}")
    print(f"  Memory   : {data.get('mem_used_mb', '?')} MB / {data.get('mem_total_mb', '?')} MB ({data.get('mem_percent', '?')}%)")
    print(f"  Disk     : {data.get('disk_used', '?')} / {data.get('disk_total', '?')} ({data.get('disk_percent', '?')}% used)")
    print(f"  Uptime   : {data.get('uptime', 'N/A')}")
    print(f"  Internet : {data.get('internet', 'N/A')}")

    # Step 4: Generate HTML
    print()
    print("Generating HTML report...")
    html = generate_html_report(raw_output, data)

    # Step 5: Save file
    filepath = save_report(html, output_dir)
    print(f"Report saved: {filepath}")
    print()
    print("Open the HTML file in your browser to view the report.")
    print("=" * 50)

    # Also save a plain text version of the raw output
    txt_path = filepath.replace(".html", ".txt")
    with open(txt_path, "w") as f:
        f.write(raw_output)
    print(f"Text log saved: {txt_path}")


if __name__ == "__main__":
    main()
