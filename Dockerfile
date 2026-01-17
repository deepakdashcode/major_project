FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
 && pip install --no-cache-dir --no-build-isolation -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1

CMD ["python", "worker.py"]
