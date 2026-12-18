FROM python:3.15.2-slim-trixie
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# pg_dump, for the backup that start_server_prod.sh takes before migrating
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN SECRET_KEY=only-for-collectstatic python manage.py collectstatic --noinput

EXPOSE 8000

# Migrates, then starts gunicorn
CMD ["sh", "start_server_prod.sh"]