FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8099

# print() reaches docker logs right away, the first start prints the admin password
ENV PYTHONUNBUFFERED=1

CMD ["python3", "main.py"]
