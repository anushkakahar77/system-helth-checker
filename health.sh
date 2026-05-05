#!/bin/bash

# health.sh — Linux System Health Checker

# Usage:
#   chmod +x health.sh
#   ./health.sh
#   ./health.sh >> /var/log/health.log   (append to log file)

# Colors for terminal output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color (reset)

# Thresholds — change these if needed
CPU_THRESHOLD=80
MEM_THRESHOLD=80
DISK_THRESHOLD=85

# Timestamp
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
HOSTNAME=$(hostname)

echo "============================================================"
echo "  SYSTEM HEALTH REPORT"
echo "  Host     : $HOSTNAME"
echo "  Time     : $TIMESTAMP"
echo "============================================================"

# 1. CPU Usage

echo ""
echo "[ CPU USAGE ]"

CPU_IDLE=$(top -bn1 | grep "Cpu(s)" | awk '{print $8}' | tr -d '%')
# Handle different top output formats
if [ -z "$CPU_IDLE" ]; then
    CPU_IDLE=$(top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/")
fi

CPU_USED=$(echo "100 - $CPU_IDLE" | bc 2>/dev/null || echo "N/A")

if [ "$CPU_USED" != "N/A" ]; then
    CPU_INT=${CPU_USED%.*}
    if [ "$CPU_INT" -ge "$CPU_THRESHOLD" ] 2>/dev/null; then
        echo -e "  Usage    : ${RED}${CPU_USED}%  !! HIGH !!${NC}"
    elif [ "$CPU_INT" -ge 60 ] 2>/dev/null; then
        echo -e "  Usage    : ${YELLOW}${CPU_USED}%  (moderate)${NC}"
    else
        echo -e "  Usage    : ${GREEN}${CPU_USED}%  (normal)${NC}"
    fi
else
    echo "  Usage    : Unable to read CPU"
fi

# CPU core count
CPU_CORES=$(nproc 2>/dev/null || echo "N/A")
echo "  Cores    : $CPU_CORES"

# Load average (1min, 5min, 15min)
LOAD=$(uptime | awk -F'load average:' '{print $2}' | xargs)
echo "  Load avg : $LOAD"


# 2. Memory Usage

echo ""
echo "[ MEMORY USAGE ]"

MEM_TOTAL=$(free -m | awk 'NR==2{print $2}')
MEM_USED=$(free -m | awk 'NR==2{print $3}')
MEM_FREE=$(free -m | awk 'NR==2{print $4}')
MEM_AVAILABLE=$(free -m | awk 'NR==2{print $7}')

if [ -n "$MEM_TOTAL" ] && [ "$MEM_TOTAL" -gt 0 ]; then
    MEM_PERCENT=$(( MEM_USED * 100 / MEM_TOTAL ))
    if [ "$MEM_PERCENT" -ge "$MEM_THRESHOLD" ]; then
        echo -e "  Used     : ${RED}${MEM_USED}MB / ${MEM_TOTAL}MB (${MEM_PERCENT}%)  !! HIGH !!${NC}"
    elif [ "$MEM_PERCENT" -ge 60 ]; then
        echo -e "  Used     : ${YELLOW}${MEM_USED}MB / ${MEM_TOTAL}MB (${MEM_PERCENT}%)  (moderate)${NC}"
    else
        echo -e "  Used     : ${GREEN}${MEM_USED}MB / ${MEM_TOTAL}MB (${MEM_PERCENT}%)  (normal)${NC}"
    fi
    echo "  Free     : ${MEM_FREE}MB"
    echo "  Available: ${MEM_AVAILABLE}MB"
else
    echo "  Unable to read memory info"
fi

# Swap usage
SWAP_TOTAL=$(free -m | awk 'NR==3{print $2}')
SWAP_USED=$(free -m | awk 'NR==3{print $3}')
if [ -n "$SWAP_TOTAL" ] && [ "$SWAP_TOTAL" -gt 0 ]; then
    echo "  Swap     : ${SWAP_USED}MB used of ${SWAP_TOTAL}MB"
else
    echo "  Swap     : None configured"
fi


# 3. Disk Usage

echo ""
echo "[ DISK USAGE ]"

df -h | grep -vE '^Filesystem|tmpfs|cdrom|udev|overlay' | while read -r line; do
    USAGE=$(echo "$line" | awk '{print $5}' | tr -d '%')
    MOUNT=$(echo "$line" | awk '{print $6}')
    SIZE=$(echo "$line" | awk '{print $2}')
    USED_DISK=$(echo "$line" | awk '{print $3}')
    AVAIL=$(echo "$line" | awk '{print $4}')

    if [ -n "$USAGE" ] && [ "$USAGE" -ge "$DISK_THRESHOLD" ] 2>/dev/null; then
        echo -e "  ${RED}${MOUNT} — ${USAGE}% used (${USED_DISK} / ${SIZE}, ${AVAIL} free)  !! HIGH !!${NC}"
    elif [ -n "$USAGE" ] && [ "$USAGE" -ge 70 ] 2>/dev/null; then
        echo -e "  ${YELLOW}${MOUNT} — ${USAGE}% used (${USED_DISK} / ${SIZE}, ${AVAIL} free)${NC}"
    else
        echo -e "  ${GREEN}${MOUNT} — ${USAGE}% used (${USED_DISK} / ${SIZE}, ${AVAIL} free)${NC}"
    fi
done


# 4. Top 5 Processes by CPU

echo ""
echo "[ TOP 5 PROCESSES (CPU) ]"
ps aux --sort=-%cpu | awk 'NR==1{print "  " $0} NR>1 && NR<=6{printf "  %-10s %-8s %-8s %s\n", $1, $2, $3"%", $11}' 2>/dev/null || \
ps aux | head -6 | awk '{printf "  %-10s %-8s %-8s %s\n", $1, $2, $3, $11}'

# 5. Top 5 Processes by Memory

echo ""
echo "[ TOP 5 PROCESSES (MEMORY) ]"
ps aux --sort=-%mem | awk 'NR>1 && NR<=6{printf "  %-10s %-8s %-8s %s\n", $1, $2, $4"%", $11}' 2>/dev/null


# 6. Network Info
echo ""
echo "[ NETWORK ]"

# Active network interfaces
ip addr show 2>/dev/null | grep -E "^[0-9]+:|inet " | while read -r line; do
    if echo "$line" | grep -q "^[0-9]"; then
        IFACE=$(echo "$line" | awk '{print $2}' | tr -d ':')
        echo "  Interface: $IFACE"
    else
        IP=$(echo "$line" | awk '{print $2}')
        echo "    IP     : $IP"
    fi
done

# Internet connectivity check
echo ""
if ping -c 1 -W 2 8.8.8.8 &>/dev/null; then
    echo -e "  Internet : ${GREEN}Connected${NC}"
else
    echo -e "  Internet : ${RED}No connection${NC}"
fi


# 7. System Uptime

echo ""
echo "[ SYSTEM INFO ]"
echo "  Uptime   : $(uptime -p 2>/dev/null || uptime)"
echo "  OS       : $(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d'"' -f2 || uname -s)"
echo "  Kernel   : $(uname -r)"
echo "  Users    : $(who | wc -l) logged in"


# 8. Running Services (common ones)

echo ""
echo "[ KEY SERVICES ]"
SERVICES=("nginx" "docker" "ssh" "mysql" "postgresql" "nodejs" "python3")
for svc in "${SERVICES[@]}"; do
    if systemctl is-active --quiet "$svc" 2>/dev/null; then
        echo -e "  $svc    : ${GREEN}running${NC}"
    elif pgrep -x "$svc" &>/dev/null; then
        echo -e "  $svc    : ${GREEN}running (process)${NC}"
    fi
done

echo ""
echo "============================================================"
echo "  END OF REPORT — $TIMESTAMP"
echo "============================================================"
echo ""
