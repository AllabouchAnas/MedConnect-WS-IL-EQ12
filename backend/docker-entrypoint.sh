#!/bin/sh
# Démarrage du conteneur : migrations, fichiers statiques, données de démo (facultatif), puis le serveur.
set -e

if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
    python manage.py migrate --noinput
    if [ "${SEED_DEMO:-0}" = "1" ]; then
        # Idempotent : ne recrée rien si les données existent déjà.
        python manage.py seed_demo
        python manage.py seed_dossier
    fi
fi

if [ "${COLLECT_STATIC:-1}" = "1" ]; then
    python manage.py collectstatic --noinput
fi

exec "$@"
