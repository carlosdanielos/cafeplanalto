FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV DATA_IP=172.20.10.21

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        iproute2 \
        iputils-ping \
        traceroute \
        dnsutils \
        curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/main.py .
COPY api/observabilidade.py .
COPY common/aguardar-eth1.sh /usr/local/bin/aguardar-eth1

RUN chmod +x /usr/local/bin/aguardar-eth1

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/aguardar-eth1"]

CMD ["uvicorn", "main:app", "--host", "172.20.10.21", "--port", "8000", "--no-access-log"]
