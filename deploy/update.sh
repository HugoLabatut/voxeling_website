#!/usr/bin/env bash
# Mise à jour d'un site Gestionara, par l'utilisateur du site, depuis le dossier du projet :
#     deploy/update.sh
# Voir docs/installation.md, « Mettre à jour ».
set -euo pipefail

cd "$(dirname "$0")/.."

SITE="$(grep -E '^GESTIONARA_SITE=' .env | cut -d= -f2- || true)"

echo "1. Code"
git pull --ff-only

echo "2. Dépendances Python"
venv/bin/pip install --quiet -r requirements.txt

echo "3. Gestionara (build du front)"
(cd gestionara && pnpm install --frozen-lockfile --silent && pnpm build)

echo "4. Base de données"
venv/bin/python manage.py migrate --noinput

echo "5. Fichiers statiques"
venv/bin/python manage.py collectstatic --noinput --verbosity 0

echo "6. Redémarrage"
if [ -n "$SITE" ] && sudo -n systemctl restart "gestionara-$SITE" 2>/dev/null; then
    echo "   gestionara-$SITE redémarré."
else
    echo "   À faire par un administrateur : sudo systemctl restart gestionara-${SITE:-<site>}"
fi

echo "7. Vérification"
venv/bin/python manage.py gestionara doctor
