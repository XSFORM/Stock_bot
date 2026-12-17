#!/usr/bin/env bash
# One-time server tuning for a slow connection (run as root from anywhere):
#   bash /opt/stock_bot/tools/speedup_server.sh
#
# 1. Shrinks the current background images (originals kept in backups/*.orig.jpg).
# 2. Enables HTTP/2 in the nginx HTTPS site (config backed up, nginx -t
#    checked, automatic rollback if the test fails).
# 3. Restarts stockweb so gzip + static caching from the code are active.
# Safe to run twice — each step skips what is already done.
set -u
APP_DIR=/opt/stock_bot
PY="$APP_DIR/venv/bin/python"
STATIC="$APP_DIR/app/web/static"

echo "== 1/3 Фоновые картинки"
for f in bg.jpg price-bg.jpg; do
  p="$STATIC/$f"
  [ -f "$p" ] || { echo "  $f — нет, пропуск"; continue; }
  mkdir -p "$APP_DIR/backups"
  orig="$APP_DIR/backups/${f%.jpg}.orig.jpg"
  [ -f "$orig" ] || cp -p "$p" "$orig"
  (cd "$APP_DIR" && "$PY" -c "
from app.utils.images import optimize_jpeg
b, a = optimize_jpeg('$p')
print(f'  $f: {b//1024} КБ -> {a//1024} КБ')
")
done

echo "== 2/3 HTTP/2 в nginx"
changed=0
backups=()
for conf in /etc/nginx/sites-enabled/*; do
  [ -f "$conf" ] || continue
  real=$(readlink -f "$conf")
  grep -qE 'listen[^;]*443[^;]*ssl' "$real" || continue
  if grep -qE 'listen[^;]*443[^;]*http2|^\s*http2\s+on' "$real"; then
    echo "  $real — HTTP/2 уже включён"
    continue
  fi
  # backup OUTSIDE /etc/nginx: a copy left in sites-enabled would be loaded
  # by nginx as a second server block
  mkdir -p "$APP_DIR/backups"
  bak="$APP_DIR/backups/nginx_$(basename "$real").bak_before_http2"
  cp -p "$real" "$bak"
  backups+=("$real|$bak")
  sed -i -E 's/(listen[^;]*443[^;]*ssl)/\1 http2/' "$real"
  echo "  $real — добавлен http2 (бэкап: $bak)"
  changed=1
done
if [ "$changed" = 1 ]; then
  if nginx -t 2>/dev/null; then
    systemctl reload nginx && echo "  nginx перезагружен"
  else
    echo "  nginx -t не прошёл — откатываю"
    for pair in "${backups[@]}"; do
      cp -p "${pair#*|}" "${pair%%|*}"
    done
    nginx -t && systemctl reload nginx
  fi
fi

echo "== 3/3 Перезапуск stockweb"
systemctl restart stockweb && sleep 1 && systemctl is-active stockweb
echo "Готово."
