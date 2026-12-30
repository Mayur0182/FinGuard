# Stage 1: Build React frontend
FROM node:22-alpine AS frontend-builder

WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./
RUN npm run build

# Stage 2: Python backend
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV OMP_NUM_THREADS=1
ENV OPENBLAS_NUM_THREADS=1
ENV MKL_NUM_THREADS=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Download runtime assets
RUN python -c "import urllib.request, zipfile, os; \
urllib.request.urlretrieve('https://github.com/Mayur0182/FinGuard/releases/download/v1.0.1/FinGuard-Cloud-v2.zip', '/tmp/runtime.zip'); \
zipfile.ZipFile('/tmp/runtime.zip').extractall('/app'); \
os.remove('/tmp/runtime.zip')"

# Verify database exists
RUN ls -lh /app/data/processed/ && \
    test -s /app/data/processed/finguard_india.duckdb

# Verify DuckDB connection
RUN python -c "import duckdb; \
conn=duckdb.connect('/app/data/processed/finguard_india.duckdb', read_only=True); \
print(conn.execute('SELECT table_schema, table_name FROM information_schema.tables').fetchall()); \
conn.close(); \
print('DuckDB connection successful')"

# Copy compiled frontend
COPY --from=frontend-builder /app/frontend/dist/ ./frontend/dist/

EXPOSE 8000

# Validate database before starting server
CMD ["sh", "-c", "test -s /app/data/processed/finguard_india.duckdb || { echo 'ERROR: DuckDB database missing'; exit 1; }; exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
