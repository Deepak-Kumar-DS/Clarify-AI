FROM python:3.12-slim

WORKDIR /app

# Frontend + backend source
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY docs/ ./docs/
COPY README.md ./

ENV ENV=production \
    DATABASE_URL=sqlite:////data/panda_ai.db

EXPOSE 8000
VOLUME ["/data"]

WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
