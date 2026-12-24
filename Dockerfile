FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py index.html weekly.csv ./
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0"]
