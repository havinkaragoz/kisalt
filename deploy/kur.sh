#!/usr/bin/env bash
# Kısalt'ı Ubuntu sunucuya kurar veya günceller. Tekrar çalıştırmak güvenlidir:
# .env dosyası ve veritabanı korunur.
#
#   sudo bash deploy/kur.sh ornek.com      alan adı ile, HTTPS açılır
#   sudo bash deploy/kur.sh 203.0.113.10   yalnızca IP ile, HTTP
set -euo pipefail

ADRES="${1:-}"
KAYNAK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HEDEF=/opt/kisalt
SITE=/etc/nginx/sites-available/kisalt

dur() { echo "HATA: $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || dur "Komutu sudo ile çalıştırın."
[[ $ADRES =~ ^[A-Za-z0-9.-]+$ ]] || dur "Alan adını veya IP adresini yazın. Örnek: sudo bash deploy/kur.sh ornek.com"

if [[ $ADRES =~ ^[0-9.]+$ ]]; then
    HTTPS=hayir; TEMEL="http://$ADRES"
else
    HTTPS=evet; TEMEL="https://$ADRES"
fi

if ! systemctl is-active --quiet kisalt && ss -ltn | grep -q '127.0.0.1:8000 \|0.0.0.0:8000 \|\*:8000 '; then
    dur "8000 portunu başka bir uygulama kullanıyor."
fi

echo "== 1/5 Paketler kuruluyor"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
PAKETLER=(python3-venv nginx curl)
[[ $HTTPS == evet ]] && PAKETLER+=(certbot python3-certbot-nginx)
apt-get install -y -qq "${PAKETLER[@]}"
/usr/bin/python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' \
    || dur "Python 3.12 veya üstü gerekli (Ubuntu 24.04 veya yenisi)."

echo "== 2/5 Uygulama kopyalanıyor"
id kisalt &>/dev/null || useradd --system --home-dir "$HEDEF" --shell /usr/sbin/nologin kisalt
install -d "$HEDEF"
if [[ $KAYNAK != "$HEDEF" ]]; then
    rm -rf "$HEDEF/app"
    cp -r "$KAYNAK/app" "$KAYNAK/requirements.txt" "$HEDEF/"
fi
[[ -d $HEDEF/venv ]] || /usr/bin/python3 -m venv "$HEDEF/venv"
"$HEDEF/venv/bin/pip" install --quiet --disable-pip-version-check -r "$HEDEF/requirements.txt"

echo "== 3/5 Ayarlar yazılıyor"
if [[ -f $HEDEF/.env ]]; then
    sed -i "s|^BASE_URL=.*|BASE_URL=$TEMEL|" "$HEDEF/.env"
else
    ANAHTAR="$(/usr/bin/python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
    (umask 077; cat > "$HEDEF/.env" <<AYAR
SECRET_KEY=$ANAHTAR
DATABASE_URL=sqlite:////var/lib/kisalt/kisalt.db
BASE_URL=$TEMEL
PRODUCTION=true
CACHE_ENABLED=true
AYAR
    )
fi
chown root:kisalt "$HEDEF/.env"
chmod 640 "$HEDEF/.env"

echo "== 4/5 Servis başlatılıyor"
cp "$KAYNAK/deploy/kisalt.service" /etc/systemd/system/kisalt.service
systemctl daemon-reload
systemctl enable --quiet kisalt
systemctl restart kisalt
for _ in {1..20}; do
    curl -fs -o /dev/null http://127.0.0.1:8000/ && break
    sleep 1
done
curl -fs -o /dev/null http://127.0.0.1:8000/ \
    || dur "Uygulama açılmadı. Ayrıntı: sudo journalctl -u kisalt -n 50"

echo "== 5/5 Nginx ayarlanıyor"
# Certbot'un eklediği HTTPS satırlarını silmemek için aynı adresin dosyasına dokunulmaz.
if ! grep -qs "server_name $ADRES;" "$SITE"; then
    sed "s/SUNUCU_ADI/$ADRES/" "$KAYNAK/deploy/nginx.conf" > "$SITE"
fi
ln -sf "$SITE" /etc/nginx/sites-enabled/kisalt
nginx -t -q
systemctl reload-or-restart nginx
if [[ $HTTPS == evet ]]; then
    certbot --nginx -d "$ADRES" --redirect --keep-until-expiring \
        || dur "HTTPS açılamadı. Alan adının bu sunucuyu gösterdiğini kontrol edip komutu tekrar çalıştırın. HTTPS açılmadan giriş yapılamaz."
fi

echo
echo "Kurulum tamam: $TEMEL"
