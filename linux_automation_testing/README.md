# Linux Automation Testing Toolkit

A safe, beginner-friendly Linux automation project built with Bash and Python.

## Features
- System health checks (CPU load, RAM, disk usage, uptime)
- File and directory backup with timestamped archives
- Permission audit for a selected directory
- Log scanner for common warning/error patterns
- Automated test runner with a clear pass/fail summary
- Optional scheduled execution using cron

The toolkit is designed to be read-only during checks. Backup creates a new archive; it does not delete or overwrite source files.

## Requirements
- Linux (Ubuntu, Debian, Fedora, Mint, etc.)
- Python 3.8+
- Bash
- Standard Linux utilities: `tar`, `find`, `df`, `free`, `uptime`

No third-party Python packages are required.

## Quick start

```bash
unzip linux_automation_testing.zip
cd linux_automation_testing
chmod +x run.sh scripts/*.sh
./run.sh
```

Or run the Python CLI directly:

```bash
python3 app/automation_toolkit.py --help
python3 app/automation_toolkit.py health
python3 app/automation_toolkit.py audit --path "$HOME"
python3 app/automation_toolkit.py scan-logs --path /var/log --limit 100
python3 app/automation_toolkit.py backup --source "$HOME/Documents" --destination "$HOME/backups"
```

Some log files under `/var/log` may require elevated permissions. Start with your own home directory if access is denied. Avoid running the whole project with `sudo` unless you understand why it is needed.

## Commands

| Command | Purpose |
|---|---|
| `health` | Reports CPU load, memory, disk and uptime |
| `audit --path PATH` | Lists files with broad write permissions |
| `scan-logs --path PATH` | Finds common error/warning terms in text logs |
| `backup --source PATH --destination PATH` | Creates a timestamped `.tar.gz` archive |
| `test` | Runs built-in automated checks |

## Optional cron schedule

Open your crontab:

```bash
crontab -e
```

Example: run a health report every day at 9:00 AM:

```cron
0 9 * * * /usr/bin/python3 /absolute/path/linux_automation_testing/app/automation_toolkit.py health >> /absolute/path/linux_automation_testing/reports/health-cron.log 2>&1
```

Replace the example path with the actual project path. Create the reports directory first:

```bash
mkdir -p reports
```

## Safety notes
- Permission audit only reports; it does not change permissions.
- Log scanner only reads files; it does not modify logs.
- Backup creates a new archive and does not remove old backups.
- Test mode uses a temporary directory and cleans up only its own temporary test data.
- Review paths before running commands, especially backup destinations.

## Project structure

```text
linux_automation_testing/
├── app/
│   └── automation_toolkit.py
├── scripts/
│   ├── run_health_check.sh
│   └── run_tests.sh
├── tests/
│   └── test_toolkit.py
├── reports/
│   └── .gitkeep
├── run.sh
├── requirements.txt
└── README.md
```
