FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --create-home app

COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY app ./app
COPY main.py ./main.py
COPY authorize.py ./authorize.py

RUN mkdir -p /app/data /app/sessions \
    && chown -R app:app /app

USER app

CMD ["python", "main.py"]
