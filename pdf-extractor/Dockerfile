FROM python:3.12-slim AS production-base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TMPDIR=/tmp

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        poppler-utils \
        tesseract-ocr \
        tesseract-ocr-spa \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM production-base AS test

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY main.py extraction.py ./
COPY tests/ ./tests/

USER app
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]

FROM production-base AS production

COPY main.py .
COPY extraction.py .

USER app

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
