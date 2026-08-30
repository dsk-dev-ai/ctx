FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /proj

COPY pyproject.toml README.md ./
COPY ctx ./ctx

RUN pip install --no-cache-dir .

ENTRYPOINT ["ctx"]
CMD ["--help"]
