# ==============================================================================
# NEXUS AI - DOCKERFILE (PYTHON 3.12 + PLAYWRIGHT CHROMIUM)
# ==============================================================================
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app

# Cài đặt các gói hệ thống cần thiết
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    libpq-dev \
    pkg-config \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Cài đặt Python requirements
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Cài đặt Playwright Chromium và các thư viện hệ thống đồ họa
RUN playwright install --with-deps chromium

# Sao chép toàn bộ mã nguồn
COPY . /app/

# Thu gom static files
RUN python backend/manage.py collectstatic --no-input

EXPOSE 8000

CMD ["gunicorn", "backend.nexus_ai.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--timeout", "120"]
