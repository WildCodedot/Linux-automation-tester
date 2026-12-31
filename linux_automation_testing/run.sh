#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$PROJECT_DIR/reports"
echo "Linux Automation Testing Toolkit"
echo "1) System health"
echo "2) Permission audit (home directory)"
echo "3) Scan logs (project reports directory)"
echo "4) Run automated tests"
echo "5) Exit"
read -r -p "Choose an option [1-5]: " choice
case "$choice" in
  1) python3 "$PROJECT_DIR/app/automation_toolkit.py" health ;;
  2) python3 "$PROJECT_DIR/app/automation_toolkit.py" audit --path "$HOME" ;;
  3) python3 "$PROJECT_DIR/app/automation_toolkit.py" scan-logs --path "$PROJECT_DIR/reports" ;;
  4) python3 "$PROJECT_DIR/app/automation_toolkit.py" test ;;
  5) exit 0 ;;
  *) echo "Invalid choice"; exit 1 ;;
esac
