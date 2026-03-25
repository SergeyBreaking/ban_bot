# FROM python:3.7
FROM python:3.11.5-slim
COPY . /app
WORKDIR /app
RUN apt-get update
RUN apt-get install -y curl
RUN pip install -r requirements.txt
RUN chmod +x gunicorn.sh
ENTRYPOINT ["./gunicorn.sh"]