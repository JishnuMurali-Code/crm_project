FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System deps for psycopg2 and common builds
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
# Upgrade pip + install with higher timeout and retries
RUN pip install --upgrade pip && \
    pip install --default-timeout=300 --retries 10 -r /app/requirements.txt

COPY . /app

# For dev, run Django dev server
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]