# Lab 3: Damn Vulnerable RESTaurant API Game (https://github.com/theowni/Damn-Vulnerable-RESTaurant-API-Game, GPL-3.0)
#
# Why not the upstream Dockerfile: it installs poetry 1.4.2, and pip backtracks on its dependencies for
# 20+ minutes. Here the application code is fetched at one pinned commit and the libraries come from the
# versions already locked in the upstream poetry.lock (requirements.txt next to this file).
#
# The upstream source is not copied into this repository (GPL-3.0); it is fetched at build time.
# The database runs in memory (DB_BACKEND=memory, supported by the app), so no PostgreSQL container is needed
# and every container restart returns the lab to its initial data.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d

ADD https://github.com/theowni/Damn-Vulnerable-RESTaurant-API-Game.git#d32d09972aec7830f5f1d4a5d274cac7aae7eb82 /src

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && cp -r /src/app /app \
    && rm -rf /src

WORKDIR /app
ENV DB_BACKEND=memory
# One worker is required: the in-memory SQLite database lives inside a single process.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8091", "--workers", "1"]
