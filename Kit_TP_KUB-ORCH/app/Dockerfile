# Image de l'application Catalogue (fil rouge des TP)
FROM python:3.12-slim
ARG VERSION=dev
LABEL org.opencontainers.image.title="catalogue" \
      org.opencontainers.image.version="${VERSION}"
WORKDIR /app
# Les dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py catalogue.py ./
# Un utilisateur sans privilèges, identifié par un numéro (utile pour runAsNonRoot dans Kubernetes)
RUN useradd --uid 10001 --create-home appli
USER 10001
ENV APP_VERSION=${VERSION} PYTHONUNBUFFERED=1
EXPOSE 5000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)"
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "app:app"]
