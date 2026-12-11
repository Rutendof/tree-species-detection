FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml ./
COPY miti ./miti
COPY models ./models
# climate rasters (~3 MB) are produced by scripts/fetch_climate.py and copied in
COPY data/climate/current.tif data/climate/future2050.tif ./data/climate/
RUN pip install --no-cache-dir .
EXPOSE 8000
CMD ["uvicorn", "miti.api:app", "--host", "0.0.0.0", "--port", "8000"]
