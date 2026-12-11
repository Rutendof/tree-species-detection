FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
COPY miti ./miti
COPY models ./models
# climate rasters (~3 MB) are produced by scripts/fetch_climate.py and copied in
COPY data/climate/current.tif data/climate/future2050.tif ./data/climate/
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir . && useradd --system --no-create-home --uid 10001 app
USER app
EXPOSE 8000
# a high ceiling (idle sockets must not lock real users out; CPU-heavy work is capped in the app) and a short keep-alive. uvicorn has no timeout for incomplete request headers, so put a reverse proxy with client_header_timeout in front of it in production
CMD ["uvicorn", "miti.api:app", "--host", "0.0.0.0", "--port", "8000", "--limit-concurrency", "1000", "--timeout-keep-alive", "5", "--no-server-header"]
