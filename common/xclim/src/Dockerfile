FROM python:3.12-slim
COPY pyproject.toml /opt/app-packages/pyproject.toml
RUN pip install --no-cache-dir "/opt/app-packages[xclim]"
