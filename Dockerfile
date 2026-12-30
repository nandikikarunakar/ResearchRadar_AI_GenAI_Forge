FROM node:24-bookworm-slim AS web
WORKDIR /src
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/index.html frontend/vite.config.js ./
COPY frontend/src ./src
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 APP_ENV=production PORT=8000
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --disable-pip-version-check --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 radar
COPY backend/*.py ./
COPY backend/routes ./routes
COPY backend/services ./services
COPY backend/migrations ./migrations
COPY --from=web /src/dist /app/frontend/dist
COPY licenses/ /app/licenses/
USER radar
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=6s --start-period=30s --retries=3 CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/api/ready',timeout=4)"
CMD ["sh","-c","exec python -m uvicorn main:app --host 0.0.0.0 --port \"$PORT\" --no-access-log --limit-concurrency 60 --timeout-keep-alive 5"]
