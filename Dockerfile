FROM python:3.12-slim
RUN pip install --no-cache-dir "dbt-postgres==1.9.*" psycopg2-binary
WORKDIR /usr/app
