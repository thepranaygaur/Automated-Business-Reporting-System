# Automated Business Reporting System

**AI-powered business intelligence, executive reporting and self-service scheduling.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white) ![Ollama](https://img.shields.io/badge/Ollama-Local_AI-222222) ![Pandas](https://img.shields.io/badge/Pandas-Analytics-150458?logo=pandas) ![Windows](https://img.shields.io/badge/Windows-Task_Scheduler-0078D4) ![Reports](https://img.shields.io/badge/Reports-PDF%20%26%20Excel-16803C)

## Overview

A local business intelligence application that converts CSV and Excel sales data into interactive dashboards, evidence-grounded executive insights and management-ready reports. Users can configure recurring reporting jobs through a self-service interface without manually editing JSON or configuring every Windows task setting.

## Business problem

Recurring manual reporting consumes analyst time and can introduce inconsistent calculations. This project separates deterministic analytics from AI-assisted interpretation and automates report generation using reusable configuration.

## Key features

- **Data preparation:** CSV/XLSX ingestion, column mapping, validation and data quality metrics.
- **Business analytics:** revenue, cost, profit, margin, distinct orders, units, average order value, period comparisons and segment rankings.
- **Visual analytics:** monthly trends, region, category, product and channel performance, and Z-score anomaly screening.
- **Reliable AI insights:** local Ollama model selects verified fact IDs and approved action IDs; deterministic fallback supports offline operation.
- **Professional exports:** PDF executive reports and formatted multi-sheet Excel workbooks.
- **Automation:** daily, weekly, monthly and custom reporting, persistent configuration, task registration, status monitoring and report history.

## Application screenshots

### Executive dashboard
![Executive dashboard](screenshots/01_dashboard.png)

### Business analytics
![Business analytics](screenshots/02_business_analytics.png)

### Anomaly screening
![Anomaly screening](screenshots/03_anomaly_detection.png)

### AI executive insights
![AI executive insights](screenshots/04_ai_insights.png)

### PDF report
![PDF report](screenshots/05_pdf_report.png)

### Excel report
![Excel report](screenshots/06_excel_report.png)

### Automation and scheduling manager
![Scheduling manager](screenshots/07_scheduling_manager.png)

### Windows Task Scheduler
![Windows Task Scheduler](screenshots/08_task_scheduler.png)

### Execution history
![Execution history](screenshots/09_execution_history.png)

## System architecture

```mermaid
flowchart TD
    UI[Streamlit Dashboard] --> SRC[CSV or Excel Source]
    UI --> CFG[Saved JSON Configuration]
    CFG --> REG[PowerShell Registration]
    REG --> TASK[Windows Task Scheduler]
    TASK --> RUN[Headless Python Runner]
    CFG --> RUN
    RUN --> SRC
    SRC --> VAL[Data Validation and Mapping]
    VAL --> KPI[KPI and Analytics Engines]
    KPI --> DASH[Interactive Visualizations]
    KPI --> FACT[Verified Business Facts]
    FACT --> AI[Local Ollama Model]
    AI --> CHECK{Valid Fact and Action IDs?}
    CHECK -->|Yes| PAY[Shared Report Payload]
    CHECK -->|No| FALL[Deterministic Fallback]
    FACT -->|AI Disabled| FALL
    FALL --> PAY
    PAY --> PDF[PDF Report]
    PAY --> XLS[Excel Workbook]
    RUN --> LOG[Execution Logs]
```

## Technology stack

| Layer | Tools |
|---|---|
| Data processing | Python, Pandas, NumPy |
| Application | Streamlit |
| Visualization | Plotly, Matplotlib |
| Local generative AI | Ollama, Qwen |
| Reporting | ReportLab, OpenPyXL |
| Configuration | JSON |
| Automation | PowerShell, Windows Task Scheduler |
| Testing | Python unittest |

## Project structure

```text
Automated-Business-Reporting-System/
├── app.py
├── run_reports.py
├── run_reports.bat
├── setup_schedule.ps1
├── requirements.txt
├── Modelfile
├── README.md
├── TESTING_REPORT.md
├── .gitignore
├── config/
│   └── reporting.json
├── data/
│   └── sample/
│       └── business_sales.csv
├── modules/
│   ├── data_processor.py
│   ├── kpi_engine.py
│   ├── analytics.py
│   ├── ai_insights.py
│   ├── report_data.py
│   ├── pdf_report.py
│   ├── excel_report.py
│   └── scheduler_ui.py
├── tests/
└── screenshots/
```

The structure shows the intended sample dataset location. Runtime reports and logs are generated locally.

## Installation (Windows PowerShell)

Python 3.10+ is recommended.

```powershell
git clone https://github.com/thepranaygaur/Automated-Business-Reporting-System.git
cd Automated-Business-Reporting-System
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Optional local AI setup

Install and start [Ollama](https://ollama.com/), then run:

```powershell
ollama pull qwen3.5:4b
ollama create reporting-assistant -f Modelfile
```

The reporting engine also works with AI disabled.

### Launch the application

```powershell
streamlit run app.py
```

## Usage

Open **Business Dashboard**, select a CSV or Excel dataset, map columns, choose a reporting period and apply filters. Review KPIs, charts and executive insights before exporting PDF or Excel reports.

| Required columns | Optional dimensions |
|---|---|
| OrderID, OrderDate, Revenue, Cost, Quantity | Region, Category, Product, Channel |

Column mapping supports datasets with different header names. Profit is calculated as revenue minus cost. Input amounts are assumed to be INR.

## Automated reporting workflow

1. Open **Automation & Scheduling**.
2. Select a persistent local dataset and configure column mapping and filters.
3. Choose reporting frequency, execution time and export preferences.
4. Save configuration to update `config/reporting.json`.
5. Review the registration script and run the following command from the project directory:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\setup_schedule.ps1"
```

6. Check task status and next execution time in the application.

Saving configuration alone does not register or update the Windows trigger. Run the registration command again after changing schedule settings. The task uses the current interactive Windows user; the computer must be available and the user logged in. Streamlit does not need to remain open.

### Headless reporting

```powershell
python run_reports.py
python run_reports.py --frequency daily --as-of 2025-12-15
python run_reports.py --frequency weekly --as-of 2025-12-15
python run_reports.py --frequency monthly --as-of 2026-01-01
```

Reports are written to `reports/pdf/` and `reports/excel/`. Execution history is stored in `logs/reporting.log`.

## Sample business results

The synthetic sales dataset covers 2025. These are historical test benchmarks, not real company results.

| Reporting period | Records | Revenue (INR) |
|---|---:|---:|
| Full year 2025 | 2,400 | 8,014,882.50 |
| December 2025 | 197 | 701,900.00 |
| 8–14 December 2025 | 52 | 166,335.00 |
| 14 December 2025 | 10 | 43,060.00 |

For these benchmarks, place the original sample at `data/sample/business_sales.csv`. Current-date automation requires fresh data; custom mode can repeat a fixed historical period.

## Testing and reliability

```powershell
python -m unittest discover -s tests -v
```

Validation covers KPI calculations, reporting periods, export generation and missing-data handling. See [TESTING_REPORT.md](TESTING_REPORT.md) for test results and verification scope. Windows scheduling and live AI behavior depend on the local environment.

## Limitations

- Local file ingestion rather than live database connectivity.
- Duplicate rows are flagged, not automatically removed; source quality counts precede filtering.
- Prior-period comparisons use equal-length days; weeks run Monday–Sunday.
- Z-score screening requires at least six observed complete months with variation and does not establish causality or fraud.
- AI prioritizes verified facts and approved recommendations rather than independently calculating metrics.
- One active interactive-user Windows task; repeated runs generate new files. No retention policy or email delivery.
- Dependencies are unpinned.

## Author

**Pranay Gaur** — [GitHub profile](https://github.com/thepranaygaur)

Portfolio project demonstrating data analytics, business intelligence, local generative AI and reporting automation.
