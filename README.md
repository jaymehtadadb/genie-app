# Genie App

A ready-to-deploy chat interface for [Databricks Genie](https://docs.databricks.com/en/genie/index.html). Ask natural language questions, and Genie generates SQL, runs it, and displays results with charts and tables — all inside a clean, branded UI.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green) ![Databricks](https://img.shields.io/badge/Databricks-Apps-red)

---

## What's Inside

```
genie-app/
├── app.py                        # FastAPI entry point
├── app.yaml                      # Databricks Apps deployment config
├── requirements.txt              # Python dependencies
├── server/
│   ├── config.py                 # ⚙️  All configurable settings live here
│   ├── genie.py                  # Genie Conversation API client
│   └── routes/
│       └── genie_routes.py       # REST API endpoints
└── frontend/
    └── dist/
        ├── index.html            # SPA shell
        ├── bg.png                # 🖼️  Background image (replaceable)
        ├── logo.png              # 🖼️  Logo / favicon (replaceable)
        └── assets/               # Built JS & CSS
```

---

## Customization

All text shown in the app is configurable in **`server/config.py`**. Edit the default values to brand the app for your use case:

| Setting | What it controls | Default |
|---------|-----------------|---------|
| `GENIE_SPACE_ID` | Which Genie Space to query | *(your space ID)* |
| `APP_TITLE` | Header title (top-left) | `Genie App` |
| `APP_SUBTITLE` | Header subtitle (below title) | `Ask questions, get answers from your data` |
| `HERO_TITLE` | Large heading on the welcome screen | `Ask your data a question` |
| `HERO_DESCRIPTION` | Paragraph below the heading | `Type a natural language question below...` |
| `POWERED_BY_TEXT` | Attribution text below the input box | `Powered by Databricks` |

Every setting can also be overridden via environment variables of the same name (e.g. `APP_TITLE=My App`).

### Replacing Images

| File | What it is | Recommended size |
|------|-----------|-----------------|
| `frontend/dist/bg.png` | Full-screen background image | 1920×1080 or larger |
| `frontend/dist/logo.png` | App logo (header icon + browser favicon) | 200×200 px, transparent PNG |

Simply replace these files with your own — keep the same filenames.

---

## Deploy to Databricks

Follow these steps to get the app running in your Databricks workspace.

### Prerequisites

- A Databricks workspace with [Databricks Apps](https://docs.databricks.com/en/apps/index.html) enabled
- A [Genie Space](https://docs.databricks.com/en/genie/index.html) already created with tables and instructions
- A SQL Warehouse available in the workspace

---

### Step 1 — Clone the repo into your workspace

1. In the Databricks sidebar, click **Workspace**.
2. Navigate to your user folder (or any folder you prefer).
3. Click the **⋮** menu → **Create** → **Git folder**.
4. Paste the repo URL:
   ```
   https://github.com/jay-mehta-data/genie-app.git
   ```
5. Click **Create Git folder**. The repo will be cloned into your workspace.

> **Tip:** Note the workspace path — you'll need it in Step 4. It will look something like:
> `/Workspace/Users/you@company.com/genie-app`

---

### Step 2 — Update configuration

Open `server/config.py` in the workspace editor and update:

1. **`GENIE_SPACE_ID`** — Replace the default ID with your Genie Space ID.
   To find it: open your Genie Space → copy the ID from the URL (`/genie/rooms/<this-part>`).

2. **Text settings** — Change `APP_TITLE`, `APP_SUBTITLE`, `HERO_TITLE`, `HERO_DESCRIPTION`, and `POWERED_BY_TEXT` to match your branding.

3. **Images** (optional) — Replace `frontend/dist/bg.png` and `frontend/dist/logo.png` with your own files.

---

### Step 3 — Create the app

1. In the Databricks sidebar, click **Apps**.
2. Click **Create app**.
3. Select **Custom app**.
4. Enter an **App name** (lowercase, hyphens only — e.g. `my-genie-app`).
5. Optionally add a description.
6. Click **Create app**. The app will begin provisioning.

---

### Step 4 — Configure app resources

Once the app is created, you need to grant it access to your Genie Space and SQL Warehouse.

1. On the app details page, click **Configure** (top-right).
2. Under **Resources**, add two resources:

   **Resource 1 — Genie Space:**
   | Field | Value |
   |-------|-------|
   | Resource type | Genie Space |
   | Resource name | `genie-space` |
   | Genie Space | *(Select your Genie Space)* |
   | Permission | CAN_RUN |

   **Resource 2 — SQL Warehouse:**
   | Field | Value |
   |-------|-------|
   | Resource type | SQL Warehouse |
   | Resource name | `sql-warehouse` |
   | SQL Warehouse | *(Select your SQL Warehouse)* |
   | Permission | CAN_USE |

   > **Important:** The resource names **must** be exactly `genie-space` and `sql-warehouse` — these match what's defined in `app.yaml`.

3. Click **Save**.

---

### Step 5 — Deploy the app

1. On the app details page, click **Deploy** (or **Create deployment**).
2. For **Source code path**, browse to the Git folder you cloned in Step 1:
   ```
   /Workspace/Users/you@company.com/genie-app
   ```
3. Click **Deploy**.
4. Wait for the deployment status to show **RUNNING** (this takes 1–2 minutes).

---

### Step 6 — Open and verify

1. Once the status shows **Running**, click the **App URL** to open it.
2. You'll see the welcome screen with your configured title and description.
3. Type a question and press **Ask** — Genie will generate SQL and return results.

---

## Update the `app.yaml` (advanced)

If you change the Genie Space ID, also update `app.yaml` so the resource binding stays in sync:

```yaml
resources:
  - name: genie-space
    genie_space:
      id: <YOUR_GENIE_SPACE_ID>    # ← update this
      permission: CAN_RUN
  - name: sql-warehouse
    sql_warehouse:
      id: <YOUR_SQL_WAREHOUSE_ID>  # ← update this
      permission: CAN_USE
```

---

## Local Development

To run locally (outside Databricks):

```bash
pip install -r requirements.txt
export DATABRICKS_PROFILE=my-profile   # your ~/.databrickscfg profile
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` in your browser.

---

## Tech Stack

- **Backend:** FastAPI + Uvicorn
- **Frontend:** React + Tailwind CSS + Recharts (pre-built)
- **API:** Databricks Genie Conversation API
- **Auth:** Databricks SDK (automatic on Apps platform, profile-based locally)
