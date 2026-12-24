# Bab 11 - Image untuk satu node BlockchainTanpaKripto
ARG BASE_IMAGE=python:3.13-slim
FROM ${BASE_IMAGE}

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY blockchaintanpakripto/ blockchaintanpakripto/
COPY node.py .

EXPOSE 5000
CMD ["python", "node.py", "--host", "0.0.0.0", "--port", "5000"]
