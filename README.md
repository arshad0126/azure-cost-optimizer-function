# Serverless Azure Cost Optimizer & Remediation

[![Azure Function Python linting](https://github.com/arshad0126/azure-cost-optimizer-function/actions/workflows/azure-function-ci.yml/badge.svg)](https://github.com/arshad0126/azure-cost-optimizer-function/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An enterprise-grade, serverless **cost optimization application** utilizing **Azure Functions (Python)** and the **Azure SDK** to automatically monitor, estimate, and report resource waste inside an Azure Subscription.

This repository provides an automated scheduler auditing resource utilization across storage and networks, routing weekly markdown summary digests directly to your **Telegram Bot API** for proactive cloud governance.

---

## 🏗️ Architecture & Control Flow

The diagram below details the serverless execution lifecycle:
1. Azure Functions Cron scheduler triggers weekly (every Monday at 8:00 AM).
2. The function connects to Azure APIs using `DefaultAzureCredential` to inspect compute and network states.
3. Waste metrics are calculated, formatted into a Markdown report, and sent to Telegram.

```mermaid
graph TD
    Trigger[1. TimerTrigger: Mondays 8:00 AM] --> Function[2. Azure Function App]
    Function --> Auth{3. DefaultAzureCredential}
    
    Auth -->|Managed Identity / CLI| SDK[4. Azure SDK Compute & Network Clients]
    
    SDK -->|List Disks| DiskCheck[Scan for Unattached Disks]
    SDK -->|List IPs| IPCheck[Scan for Unassociated IPs]
    SDK -->|List Snapshots| SnapCheck[Scan for Expired Snapshots >30 Days]
    
    DiskCheck & IPCheck & SnapCheck --> Calc[5. Calculate Waste & savings]
    
    Calc --> Report[6. Format Markdown Table]
    Report --> TeleAPI[7. Telegram Bot HTTP API]
    TeleAPI --> Phone[8. Received on Telegram / Phone]
```

---

## 📈 Audited Resource Standards & Cost Equations

The optimizer identifies the following orphaned items and uses conservative baseline pricing metrics:

### 1. Unattached Managed Disks
- **Standard:** Disks that have a state of `Unattached` (not bound to any Virtual Machine).
- **Cost Metric:** **`$0.08 per GB / month`** (equivalent to Standard HDD S10-S15 pricing averages).
- *Formula:* `Savings = Size (GB) * $0.08`

### 2. Unassociated Public IP Addresses
- **Standard:** Allocations where `ip_configuration` is `None` (reserved public IPs sitting idle, which Azure bills at higher rates than active ones).
- **Cost Metric:** **`$3.65 / month`** ($0.005 / hour static IP rate).
- *Formula:* `Savings = Count * $3.65`

### 3. Expired Virtual Machine Snapshots
- **Standard:** Snapshots (backups of disk states) that have a creation timestamp older than 30 days.
- **Cost Metric:** **`$0.05 per GB / month`** (standard backup snapshot storage pricing).
- *Formula:* `Savings = Size (GB) * $0.05`

---

## 📂 Repository Structure

```directory
azure-cost-optimizer-function/
├── .github/
│   └── workflows/
│       └── azure-function-ci.yml    # CI Pipeline checking python flake8 & black formatting
├── alertmanager/
│   └── alertmanager.yml            # Alert routing & Telegram layout configurations
├── app/
│   ├── Dockerfile                  # Application build specifications
│   ├── package.json
│   └── server.js                   # Node API instrumented with prom-client metrics
├── grafana/
│   └── provisioning/               # Automated dashboards-as-code configurations
│       ├── dashboards/
│       │   ├── dashboards.yaml
│       │   └── node-app-dashboard.json # Pre-built dashboard panels
│       └── datasources/
│           └── datasources.yaml    # Pre-wired Prometheus datasource
├── prometheus/
│   ├── prometheus.yml              # Main scraper intervals and jobs definition
│   └── alert.rules.yml             # PromQL rules for high error rate, latency, and down state
├── docker-compose.yml              # Multi-container orchestration config
├── run-observability.bat           # Utility script to boot Node API locally
└── README.md                       # Comprehensive guide
```
*(Wait, folder structure placeholder update for this repository)*:

```directory
azure-cost-optimizer-function/
├── .github/
│   └── workflows/
│       └── azure-function-ci.yml   # CI Pipeline verifying python flake8 & black styles
├── .gitignore
├── host.json                       # Functions runtime metadata
├── local.settings.json             # Key/value settings (Subscription ID, Telegram tokens)
├── requirements.txt                # Python dependencies (azure-mgmt, requests)
├── function_app.py                 # Azure Function code executing queries & cost algebra
├── dry_run.py                      # Local script to execute analysis mock-tests
├── run-optimizer.bat               # Installs virtualenv packages and runs console tests
└── README.md                       # High-quality documentation
```

---

## 💻 Local Testing & Dry-Run Guide

You can run the optimizer locally to check the report layout and verify Telegram Bot API integrations without needing active Azure credentials.

### Prerequisites
- [Python 3.10+](https://www.python.org/downloads/)

### 1. Configure Local Settings
Open `local.settings.json` and insert your Telegram tokens (see the Telegram Bot guide in Module 4):
```json
{
  "IsEncrypted": false,
  "Values": {
    "TELEGRAM_BOT_TOKEN": "YOUR_TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID": "YOUR_TELEGRAM_CHAT_ID",
    "AZURE_SUBSCRIPTION_ID": "YOUR_AZURE_SUBSCRIPTION_ID_PLACEHOLDER"
  }
}
```
*Note: If `AZURE_SUBSCRIPTION_ID` is left as placeholder, the application automatically falls back to generating a mock list of resources and sends it to Telegram so you can instantly verify the formatting.*

### 2. Double-Click `run-optimizer.bat`
This batch script will:
1. Create a local python virtual environment (`.venv`).
2. Activate it and install SDK packages silently.
3. Run `dry_run.py` to trigger the analysis.
4. Output the results on the console and send the message to Telegram!

---

## 🚀 CI Pipeline Audits

The GitHub Actions pipeline (`.github/workflows/azure-function-ci.yml`) runs on every commit:
1. **Formatting check (Black):** Audits Python syntax rules and formatting conventions.
2. **Static Code Analysis (Flake8):** Scans for syntax bugs, unused imports, and style problems.
