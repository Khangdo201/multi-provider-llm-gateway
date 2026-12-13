FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv==0.13.15

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-install-project

COPY src ./src
COPY tests ./tests

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

EXPOSE 8501

CMD ["python", "-m", "streamlit", "run", "src/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
