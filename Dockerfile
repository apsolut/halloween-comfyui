# Scare Me: tiny web server, generation runs on Comfy Cloud (no GPU here).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY halloween ./halloween
RUN pip install --no-cache-dir -e .
ENV HALLOWEEN_DATA=/data
VOLUME ["/data"]
EXPOSE 8791
CMD ["halloween", "--host", "0.0.0.0", "--port", "8791"]
