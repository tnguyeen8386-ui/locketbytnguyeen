FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY server.py /app/server.py
COPY api /app/api
COPY data /app/data

ENV PORT=8080
ENV HOST=0.0.0.0
EXPOSE 8080

CMD ["python", "-u", "server.py"]
