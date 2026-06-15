import os
import json
import logging
from function_app import weekly_cost_optimizer

# Setup logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class MockTimerRequest:
    """Mock object mimicking the Azure TimerRequest trigger input."""
    def __init__(self):
        self.past_due = False

def load_settings():
    """Reads settings from local.settings.json and sets environment variables."""
    settings_file = "local.settings.json"
    if os.path.exists(settings_file):
        try:
            with open(settings_file, "r") as f:
                data = json.load(f)
                values = data.get("Values", {})
                for key, val in values.items():
                    os.environ[key] = str(val)
            logging.info("Loaded configurations from local.settings.json")
        except Exception as e:
            logging.error(f"Failed to parse settings file: {e}")
    else:
        logging.warning("local.settings.json not found. Running with default system envs.")

if __name__ == "__main__":
    print("===================================================")
    print("   Azure Cost Optimizer Local Dry-Run Console      ")
    print("===================================================")
    
    # Load configuration
    load_settings()
    
    # Run the weekly cost optimizer trigger function manually
    mock_timer = MockTimerRequest()
    weekly_cost_optimizer(mock_timer)
    
    print("\n===================================================")
    print("   Execution finished. If tokens exist, check phone!")
    print("===================================================")
