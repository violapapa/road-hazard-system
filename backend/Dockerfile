FROM python:3.11-slim AS runtime

ARG INSTALL_AI=false
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN if [ "$INSTALL_AI" = "true" ]; then \
      apt-get update && apt-get install -y --no-install-recommends ffmpeg libgl1 libglib2.0-0 && \
      rm -rf /var/lib/apt/lists/*; \
    fi
COPY requirements.txt requirements.lock requirements-ai.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt && \
    if [ "$INSTALL_AI" = "true" ]; then \
      pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1 torchvision==0.24.1 && \
      pip install -r requirements-ai.txt; \
    fi
COPY alembic.ini ./
COPY app ./app
COPY worker ./worker
COPY scripts ./scripts
ENV YOLO_CONFIG_DIR=/tmp/ultralytics
RUN useradd --create-home --uid 10001 appuser && mkdir -p /storage /tmp/ultralytics && chown -R appuser:appuser /app /storage /tmp/ultralytics
USER appuser
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
