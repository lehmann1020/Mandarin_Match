FROM python:3.15.2-slim-trixie
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --upgrade pip
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN SECRET_KEY=only-for-collectstatic python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["sh", "-c", "gunicorn mandarin_proj.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2"]