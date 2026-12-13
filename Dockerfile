# Build the frontend, then serve it together with the API from one container.
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
# Shown in the Terms/Privacy pages (build-time): docker build --build-arg VITE_CONTACT_EMAIL=...
ARG VITE_OPERATOR_NAME="Your Name or Company"
ARG VITE_CONTACT_EMAIL="you@example.com"
ARG VITE_JURISDICTION="Your State/Province, Country"
# Remove any node_modules copied from a developer machine (Windows binaries break on Linux)
RUN rm -rf node_modules dist && npm install --no-audit --no-fund && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=web /web/dist frontend/dist
ENV DB_PATH=/data/returnguard.db TRUST_PROXY=1
VOLUME /data
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
