import os
from databricks.sdk import WorkspaceClient

IS_DATABRICKS_APP = bool(os.environ.get("DATABRICKS_APP_NAME"))

# ──────────────────────────────────────────────
# APP CONFIGURATION — edit these defaults
# ──────────────────────────────────────────────
GENIE_SPACE_ID = os.environ.get(
    "GENIE_SPACE_ID",
    "01f0da3317ad1949b84f16a427c6fd39",  # <-- your Genie space ID
)
APP_TITLE = os.environ.get(
    "APP_TITLE",
    "Genie App",                          # <-- app name shown in header
)
APP_SUBTITLE = os.environ.get(
    "APP_SUBTITLE",
    "Ask questions, get answers from your data",  # <-- subtitle under the name
)
HERO_TITLE = os.environ.get(
    "HERO_TITLE",
    "Ask your data a question",
)
HERO_DESCRIPTION = os.environ.get(
    "HERO_DESCRIPTION",
    "Type a natural language question below. Genie will generate SQL, run it, and display the results with charts and tables.",
)
POWERED_BY_TEXT = os.environ.get(
    "POWERED_BY_TEXT",
    "Powered by Databricks",
)


def get_workspace_client() -> WorkspaceClient:
    if IS_DATABRICKS_APP:
        return WorkspaceClient()
    else:
        profile = os.environ.get("DATABRICKS_PROFILE", "DEFAULT")
        return WorkspaceClient(profile=profile)


def get_workspace_host() -> str:
    if IS_DATABRICKS_APP:
        host = os.environ.get("DATABRICKS_HOST", "")
        if host and not host.startswith("http"):
            host = f"https://{host}"
        return host
    client = get_workspace_client()
    return client.config.host


def get_auth_headers() -> dict:
    client = get_workspace_client()
    headers = client.config.authenticate()
    return headers
