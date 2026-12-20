FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -M sentinel && install -d -o sentinel /data
COPY backend/app app
COPY backend/alembic alembic
COPY backend/alembic.ini .
USER sentinel
ENV DATABASE_URL=sqlite:////data/trustpay.db
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health',timeout=3)"
CMD ["sh","-ec","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log"]
