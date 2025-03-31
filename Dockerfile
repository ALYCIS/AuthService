FROM python:3.11-slim

# Créer un utilisateur non-root
RUN groupadd -r authuser && useradd -r -g authuser -m -d /home/authuser authuser

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Installer uv via pip
RUN pip install --no-cache-dir uv

# Créer les répertoires nécessaires
RUN mkdir -p /var/log/auth /data/excel_files \
    && chown -R authuser:authuser /var/log/auth /data/excel_files /app

# Copier tout le contenu du projet, à l'exception des fichiers à ignorer
COPY --chown=authuser:authuser . .

# Supprimer les fichiers et dossiers qui ne devraient pas être dans l'image
RUN rm -rf .git .idea .venv __pycache__ build dist *.pyc *.pyo *.egg-info

# Installer les dépendances Python avec uv
RUN uv pip install --system -e .

# Passer à l'utilisateur non-root
USER authuser

# Exposer le port
EXPOSE 8000

# Variables d'environnement pour uvicorn (utilisé dans __main__.py)
ENV PORT=8000
ENV WORKERS=1
ENV LOG_LEVEL=INFO
ENV LOG_DIRECTORY=/var/log/auth

# Make entrypoint executable
RUN chmod +x ./scripts/entrypoint.sh

# Commande par défaut
#CMD ["uv", "run", "__main__.py"]

ENTRYPOINT ["./scripts/entrypoint.sh"]
