FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m nextmove
COPY app app
COPY static static
COPY data data
COPY evals/results.json evals/results.json
RUN mkdir -p /app/storage && chown -R nextmove:nextmove /app
USER nextmove
ENV DATABASE_PATH=/app/storage/nextmove.db PORT=8000 SECURE_COOKIES=false
EXPOSE 8000
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
