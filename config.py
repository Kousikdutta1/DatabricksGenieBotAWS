import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class DefaultConfig:
    """Configuration for Databricks Genie Bot"""

    # Server Configuration
    PORT = int(os.environ.get("PORT", 8000))
    
    # Databricks Configuration
    DATABRICKS_SPACE_ID = os.environ.get("DATABRICKS_SPACE_ID", "01f084aa37e6116099140dff2d5ab6bd")
    DATABRICKS_HOST = os.environ.get("DATABRICKS_HOST", "https://dbc-9b6aab2a-5657.cloud.databricks.com")
    DATABRICKS_TOKEN = os.environ.get("DATABRICKS_TOKEN", "dapi6965adfd4307426967aec6b17b7140e1")
    
    # Optional: Bot Framework Configuration (only if you need it later)
    APP_ID = os.environ.get("MicrosoftAppId", "")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword", "")
    APP_TYPE = os.environ.get("MicrosoftAppType", "")
    APP_TENANTID = os.environ.get("MicrosoftAppTenantId", "")
    
    def __init__(self):
        # Validate required configuration
        if not self.DATABRICKS_TOKEN:
            raise ValueError("DATABRICKS_TOKEN is required")
        if not self.DATABRICKS_HOST:
            raise ValueError("DATABRICKS_HOST is required")
        if not self.DATABRICKS_SPACE_ID:
            raise ValueError("DATABRICKS_SPACE_ID is required")