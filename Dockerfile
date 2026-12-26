FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home grove && mkdir /state && chown grove /state
COPY backend/ backend/
COPY main.py .
COPY data/ data/
COPY static/ static/
ENV GROVE_DB=/state/plan.sqlite3 PYTHONDONTWRITEBYTECODE=1
USER grove
EXPOSE 8000
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0"]
