# Misma version de PostgreSQL que la base, para que pg_dump sea compatible
FROM postgres:16.4

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY respaldo/respaldo.py /srv/respaldo.py

CMD ["python3", "-u", "/srv/respaldo.py"]
