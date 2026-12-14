# Automated Business Reporting System

A local, self-service business intelligence and reporting application that turns CSV or Excel sales data into interactive dashboards, evidence-grounded executive insights, PDF/Excel reports and scheduled reporting jobs.

## Features
- Data validation, reusable column mapping and segment filters.
- Revenue, profit, margin, distinct orders, units and equal-length prior-period comparisons.
- Monthly trends, regional/category/product/channel analysis, rankings and Z-score screening.
- Local Ollama model selects verified fact IDs and approved action IDs; deterministic fallback works without AI.
- PDF executive reports and formatted multi-sheet Excel workbooks.
- In-app configuration, Windows Task Scheduler registration, task management, logs and report history.

## Architecture
```mermaid
flowchart TD
 A[CSV / Excel] --> B[Validation and mapping]
 B --> C[KPI and analytics engines]
 C --> D[Verified business facts]
 D --> E[Ollama fact selection]
 E --> F[Validate IDs]
 F --> G[Shared report payload]
 D --> H[Rule-based fallback]
 H --> G
 F -->|Invalid response| H
 C --> I[Streamlit dashboard]
 G --> J[PDF and Excel]
 K[Scheduling workspace] --> L[JSON configuration]
 L --> M[Windows Task Scheduler]
 M --> N[Headless Python runner]
 N --> A
 J --> O[Saved reports and logs]
```

## Setup (Windows PowerShell)
Python 3.10+ recommended. From the project directory:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
For optional AI insights, install and start Ollama, then run:
```powershell
ollama pull qwen3.5:4b
ollama create reporting-assistant -f Modelfile
```

## Usage
Open Business Dashboard to upload a dataset or use the bundled synthetic sample. Map OrderID, OrderDate, Revenue, Cost and Quantity; optional dimensions are Region, Category, Product and Channel. Select dates and filters, generate insights if desired, and prepare PDF/Excel exports.

For recurring reports, open Automation & Scheduling, enter a persistent local dataset path, choose dates/frequency, execution time and export options, then save configuration. Register or update the Windows task from the project folder:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\setup_schedule.ps1"
```
Review the script before executing. The task runs as the current interactive Windows user; the computer must be available and the user logged in. Streamlit need not be open. Saving configuration does not register or update the trigger until the command runs. Use one active schedule; registration replaces the named task.

## Headless reporting and tests
```powershell
python run_reports.py
python run_reports.py --frequency daily --as-of 2025-12-15
python run_reports.py --frequency weekly --as-of 2025-12-15
python run_reports.py --frequency monthly --as-of 2026-01-01
python -m unittest discover -s tests -v
```
The sample covers 2025, so current-date reporting requires fresh input. Custom mode repeats fixed dates. Reports are saved under `reports/pdf` and `reports/excel`; execution history is in `logs/reporting.log`.

## Sample results
| Period | Rows | Revenue (INR) |
|---|---:|---:|
| 2025 | 2400 | 8,014,882.50 |
| December 2025 | 197 | 701,900 |
| 8–14 December 2025 | 52 | 166,335 |
| 14 December 2025 | 10 | 43,060 |

See [testing report](TESTING_REPORT.md) for verification scope.

## Screenshots
Add your own screenshots to `screenshots/` (dashboard, analytics, insights, exports, scheduling, registered task and execution history). No screenshots are bundled in this release.

## Limitations
- Local file ingestion, not live database ingestion; INR reporting assumes input amounts are INR.
- Duplicate rows are flagged rather than automatically removed. Data quality counts refer to the source before filters.
- Prior-period comparison uses equal-length days; weekly reporting uses Monday–Sunday.
- Z-score screening requires at least six observed complete calendar months with variation; it is not a seasonality model or proof of fraud.
- AI prioritizes supplied facts and approved recommendations, not unrestricted causal analysis.
- Single interactive-user Windows task; repeated runs create new files, not idempotent outputs. No retention policy or email delivery.
- Dependencies are unpinned; live UI and Windows tests depend on the local environment.

## Technology
Python, Pandas, NumPy, Streamlit, Plotly, Matplotlib, Ollama, ReportLab, OpenPyXL, JSON, PowerShell and Windows Task Scheduler.
