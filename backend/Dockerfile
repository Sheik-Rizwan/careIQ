FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=app.django_settings

WORKDIR /app

# System dependencies for psycopg2, cryptography, and pg_dump
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate RSA keys for JWT if they don't exist
RUN mkdir -p /app/keys && \
    if [ ! -f /app/keys/private.pem ]; then \
        openssl genrsa -out /app/keys/private.pem 2048 && \
        openssl rsa -in /app/keys/private.pem -pubout -out /app/keys/public.pem; \
    fi

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
