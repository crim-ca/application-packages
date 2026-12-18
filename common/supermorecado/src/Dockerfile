FROM python:3.12-slim
COPY common/supermorecado/src/apt-packages.txt /tmp/apt-packages.txt
RUN apt-get update && xargs -a /tmp/apt-packages.txt apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml /opt/app-packages/pyproject.toml
RUN pip install --no-cache-dir "/opt/app-packages[supermorecado]"
