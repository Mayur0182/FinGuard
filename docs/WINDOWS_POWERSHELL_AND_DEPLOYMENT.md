# FinGuard India 360 — Windows PowerShell Installation, MySQL 8 & Docker Deployment Guide

Optimized for **Intel Core i5 (11th Gen), 16 GB RAM, CPU-only** laptops (no GPU or paid cloud APIs required).

## 1. Windows PowerShell Quick Start (Local Execution)

```powershell
# 1. Navigate to project root
cd FinGuard-India-360

# 2. Create and activate Python 3.11 virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Extract supplied ZIP archives into data/official and data/synthetic (if starting fresh)
Expand-Archive -Path ".\FinGuard_India_Official_Banking_Data.zip" -DestinationPath ".\data\official" -Force
Expand-Archive -Path ".\FinGuard_India_Synthetic_Transactions.zip" -DestinationPath ".\data\synthetic" -Force

# 5. Run the complete reproducible analytical & ML pipeline (~2 minutes on i5 CPU)
python src/ingestion/etl_pipeline.py
python src/analytics/sql_queries_catalog.py
python src/analytics/statistical_research.py
python src/models/train_fraud_models.py
python src/models/customer_segmentation.py
python src/models/financial_forecasting.py
python scripts/generate_notebooks_and_powerbi.py

# 6. Run automated test suite
$env:PYTHONPATH="."
pytest -v tests/test_finguard_india.py

# 7. Build React + TypeScript Frontend
cd frontend
npm install
npm run build
cd ..

# 8. Launch FastAPI + React Production Server (http://127.0.0.1:8000)
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** for the 16-module dashboard and **http://127.0.0.1:8000/docs** for interactive OpenAPI documentation.

## 2. Optional MySQL 8 Setup (Windows / Docker)

```powershell
# Start MySQL 8 + FinGuard API via Docker Compose
docker compose up -d --build

# Or run DDL manually against local MySQL 8:
mysql -u root -p < database/schemas/01_mysql_schemas_and_tables.sql
mysql -u root -p < database/indexes/03_mysql_indexes.sql
mysql -u root -p < database/views/04_mysql_views.sql
mysql --local-infile=1 -u root -p < database/schemas/02_mysql_import.sql
```

## 3. Capturing Live Browser Screenshots Locally (Windows PowerShell)

```powershell
# While uvicorn is running on http://127.0.0.1:8000:
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$pages = @("executive","banking","payments","geospatial","fraud_investigation","credit_risk","segmentation","forecasting","sql","model_lab")
foreach ($p in $pages) {
  & $chrome --headless=new --window-size=1440,950 --screenshot="screenshots\live_$p.png" "http://127.0.0.1:8000/?page=$p"
}
```
