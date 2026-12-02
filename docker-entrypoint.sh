
#!/bin/sh
# docker-entrypoint.sh — punto de entrada del contenedor ERP Django (Render)
set -e
 
echo "==> [entrypoint] Migraciones..."
python manage.py migrate --noinput
 
echo "==> [entrypoint] Estáticos..."
python manage.py collectstatic --noinput --clear
 
echo "==> [entrypoint] Verificando WeasyPrint..."
python -c "import weasyprint; print('WeasyPrint', weasyprint.__version__)"
 
# Crea el superusuario solo si hay variables definidas; si ya existe, continúa.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    echo "==> [entrypoint] Superusuario..."
    python manage.py createsuperuser --noinput || echo "Superusuario ya existe, continuando."
fi
 
echo "==> [entrypoint] Iniciando Gunicorn..."
exec gunicorn core.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 --log-file - --access-logfile -
 