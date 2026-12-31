FROM python:3.13-slim-trixie
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY migrations migrations
COPY collector.zip .
COPY ui/dist static
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["uvicorn","server:app","--host","0.0.0.0","--port","8443","--no-proxy-headers","--no-access-log","--ssl-certfile","/tls/server.crt","--ssl-keyfile","/tls/server.key"]
