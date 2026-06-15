import os
import logging
from datetime import datetime, timezone
import requests
import azure.functions as func
from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient

app = func.FunctionApp()

# Estimated Azure pricing metrics (Standard HDD values)
COST_PER_GB_DISK = 0.080  # $0.08 per GB per month for unattached disks
COST_ORPHANED_IP = 3.65   # $3.65 per month for unassociated static IP
COST_PER_GB_SNAP = 0.050  # $0.05 per GB per month for snapshots

def send_telegram_message(token, chat_id, text):
    """Utility to dispatch markdown messages to Telegram Bot API."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
      }
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            logging.info("Telegram notification sent successfully.")
        else:
            logging.error(f"Telegram returned error code {response.status_code}: {response.text}")
    except Exception as e:
        logging.error(f"Failed to dispatch Telegram HTTP request: {str(e)}")

def generate_mock_report():
    """Generates sample mock resources for dry-run verification purposes."""
    logging.info("Azure connection not configured or failed. Generating mock data report...")
    
    mock_disks = [
      {"name": "disk-db-old-temp", "rg": "rg-data-prod", "size": 128, "cost": 10.24},
      {"name": "disk-testing-vm", "rg": "rg-dev-sandbox", "size": 64, "cost": 5.12}
    ]
    mock_ips = [
      {"name": "ip-bastion-unused", "rg": "rg-network-dev", "ip": "52.184.22.91", "cost": 3.65}
    ]
    mock_snaps = [
      {"name": "snap-app-202512", "rg": "rg-backup-prod", "size": 100, "age": 92, "cost": 5.00}
    ]
    
    total_savings = sum(d["cost"] for d in mock_disks) + sum(ip["cost"] for ip in mock_ips) + sum(s["cost"] for s in mock_snaps)
    
    report = f"🤖 *Azure Cost Optimization Report (MOCK DATA)*\n"
    report += f"Generated on: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`\n\n"
    
    report += "*💾 Unattached Managed Disks:*\n"
    for d in mock_disks:
        report += f"• `{d['name']}` | RG: `{d['rg']}` | Size: `{d['size']}GB` | Waste: `${d['cost']}/mo`\n"
    
    report += "\n*🌐 Unassociated Public IP Addresses:*\n"
    for ip in mock_ips:
        report += f"• `{ip['name']}` | RG: `{ip['rg']}` | IP: `{ip['ip']}` | Waste: `${ip['cost']}/mo`\n"
        
    report += "\n*📸 Expired Snapshots (>30 Days):*\n"
    for s in mock_snaps:
        report += f"• `{s['name']}` | RG: `{s['rg']}` | Age: `{s['age']} days` | Waste: `${s['cost']}/mo`\n"
        
    report += f"\n💰 *Potential Monthly Savings: ${total_savings:.2f}*"
    return report

def run_cost_analysis(subscription_id):
    """Queries Azure APIs to find unattached and expired resource costs."""
    logging.info(f"Connecting to Azure subscription: {subscription_id}")
    credential = DefaultAzureCredential()
    
    compute_client = ComputeManagementClient(credential, subscription_id)
    network_client = NetworkManagementClient(credential, subscription_id)
    
    report_lines = []
    total_savings = 0.0
    
    # 1. Scan Managed Disks
    report_lines.append("*💾 Unattached Managed Disks:*")
    disks = compute_client.disks.list()
    found_disks = False
    for disk in disks:
        if disk.disk_state == "Unattached":
            found_disks = True
            rg = disk.id.split('/')[4]
            size = disk.disk_size_gb
            cost = size * COST_PER_GB_DISK
            total_savings += cost
            report_lines.append(f"• `{disk.name}` | RG: `{rg}` | Size: `{size}GB` | Waste: `${cost:.2f}/mo`")
    if not found_disks:
        report_lines.append("• _No unattached disks detected._")
        
    # 2. Scan Public IP Addresses
    report_lines.append("\n*🌐 Unassociated Public IP Addresses:*")
    ips = network_client.public_ip_addresses.list_all()
    found_ips = False
    for ip in ips:
        if ip.ip_configuration is None:
            found_ips = True
            rg = ip.id.split('/')[4]
            ip_val = ip.ip_address or "Static Allocation"
            total_savings += COST_ORPHANED_IP
            report_lines.append(f"• `{ip.name}` | RG: `{rg}` | IP: `{ip_val}` | Waste: `${COST_ORPHANED_IP:.2f}/mo`")
    if not found_ips:
        report_lines.append("• _No unassociated public IPs detected._")
        
    # 3. Scan Snapshots
    report_lines.append("\n*📸 Expired Snapshots (>30 Days):*")
    snapshots = compute_client.snapshots.list()
    found_snapshots = False
    now = datetime.now(timezone.utc)
    for snap in snapshots:
        created_time = snap.time_created
        age_days = (now - created_time).days
        if age_days > 30:
            found_snapshots = True
            rg = snap.id.split('/')[4]
            size = snap.disk_size_gb
            cost = size * COST_PER_GB_SNAP
            total_savings += cost
            report_lines.append(f"• `{snap.name}` | RG: `{rg}` | Age: `{age_days} days` | Waste: `${cost:.2f}/mo`")
    if not found_snapshots:
        report_lines.append("• _No expired snapshots detected._")
        
    report_lines.append(f"\n💰 *Potential Monthly Savings: ${total_savings:.2f}*")
    
    header = f"🤖 *Azure Cost Optimization Report*\nGenerated on: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`\n\n"
    return header + "\n".join(report_lines)

# Timer trigger executing weekly on Monday at 8:00 AM (0 0 8 * * 1)
@app.timer_trigger(schedule="0 0 8 * * 1", arg_name="myTimer", run_on_startup=False, use_monitor=True)
def weekly_cost_optimizer(myTimer: func.TimerRequest) -> None:
    logging.info('Executing Weekly Azure Cost Optimization audit...')
    
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    sub_id = os.getenv("AZURE_SUBSCRIPTION_ID")
    
    # Check if we should fallback to mock data (for dry-runs or missing tokens)
    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN_PLACEHOLDER":
        logging.warning("Telegram Bot Token is missing or placeholder. Running locally to stdout only.")
        report = generate_mock_report()
        print(report)
        return

    try:
        if not sub_id or sub_id == "YOUR_AZURE_SUBSCRIPTION_ID_PLACEHOLDER":
            # Fallback to mock data reporting to show Telegram integration works
            report = generate_mock_report()
        else:
            # Run live Azure API checks
            report = run_cost_analysis(sub_id)
            
        send_telegram_message(token, chat_id, report)
    except Exception as e:
        logging.error(f"Error executing analysis: {str(e)}")
        # Send error alert notification
        send_telegram_message(token, chat_id, f"❌ *Azure Cost Optimizer Execution Failed*\nError details: `{str(e)}`")
