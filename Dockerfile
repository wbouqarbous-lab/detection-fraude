FROM python:3.12-slim
# libgomp1 est necessaire a LightGBM
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
COPY src/ src/
ENV PYTHONPATH=src PYTHONUNBUFFERED=1
