FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir -U pip \
    && pip install --no-cache-dir -e .

COPY config ./config
COPY web ./web
COPY .streamlit ./.streamlit
COPY .env.example ./

EXPOSE 8501

CMD ["python", "-m", "streamlit", "run", "web/app.py", "--server.address", "0.0.0.0", "--server.port", "8501"]
