import os
from dotenv import load_dotenv

# Load environment variables from .env file (local dev only)
load_dotenv()

class DefaultConfig:
    """Configuration for Databricks Genie Bot"""

    # Server Configuration
    PORT = int(os.environ.get("PORT", 8000))
    
    # Databricks Configuration (✅ no hardcoded secrets)
    DATABRICKS_SPACE_ID = os.environ.get("DATABRICKS_SPACE_ID")
    DATABRICKS_HOST = os.environ.get("DATABRICKS_HOST")
    DATABRICKS_TOKEN = os.environ.get("DATABRICKS_TOKEN")
    
    # Optional: Bot Framework Configuration
    APP_ID = os.environ.get("MicrosoftAppId")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword")
    APP_TYPE = os.environ.get("MicrosoftAppType")
    APP_TENANTID = os.environ.get("MicrosoftAppTenantId")
    
    def __init__(self):
        # Validate required configuration
        if not self.DATABRICKS_TOKEN:
            raise ValueError("❌ Missing environment variable: DATABRICKS_TOKEN")
        if not self.DATABRICKS_HOST:
            raise ValueError("❌ Missing environment variable: DATABRICKS_HOST")
        if not self.DATABRICKS_SPACE_ID:
            raise ValueError("❌ Missing environment variable: DATABRICKS_SPACE_ID")