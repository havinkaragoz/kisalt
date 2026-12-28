# Kısalt

FastAPI ile güvenli link kısaltma servisi. Uzun bir adresi kısa bir linke çevirir ve kaç kez açıldığını gösterir.

- Kayıt, giriş ve çıkış
- Link kısaltma, listeleme, silme ve tıklanma sayısı
- Bellek içi cache (cachetools)
- Mobil uyumlu arayüz (Bootstrap)
- OWASP Top 10'a göre güvenlik önlemleri

## Lokalde çalıştırma (Windows)

```
python -m venv venv
venv\Scripts\python -m pip install -r requirements-dev.txt
copy .env.example .env
```

`.env` içindeki `SECRET_KEY` boş bırakılamaz. Şu komutun yazdığı değeri oraya yapıştırın:

```
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Başlatın ve http://localhost:8000 adresini açın (API dokümanı: `/docs`):

```
venv\Scripts\python -m uvicorn app.main:app --reload
```

## Testler

```
venv\Scripts\python -m pytest
venv\Scripts\python -m bandit -r app
venv\Scripts\python -m pip_audit -r requirements.txt
```

OWASP ZAP çıktıları `rapor/` klasöründedir.

## Sunucuya kurulum (Ubuntu)

Sunucunun Python sürümü lokaldekiyle uyumlu olmalıdır (testler 3.13 ile yapıldı).

```
sudo apt install git python3-venv nginx certbot python3-certbot-nginx
sudo useradd --system --home /opt/kisalt kisalt
sudo git clone https://github.com/havinkaragoz/kisalt.git /opt/kisalt
cd /opt/kisalt
sudo python3 -m venv venv
sudo venv/bin/pip install -r requirements.txt
sudo cp .env.example .env
sudo nano .env
sudo chown -R kisalt:kisalt /opt/kisalt
sudo chmod 600 .env
sudo cp deploy/kisalt.service /etc/systemd/system/
sudo systemctl enable --now kisalt
sudo cp deploy/nginx.conf /etc/nginx/sites-available/kisalt
sudo nano /etc/nginx/sites-available/kisalt
sudo ln -s /etc/nginx/sites-available/kisalt /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d ALANADINIZ
```

- `.env` içinde yeni bir `SECRET_KEY`, `BASE_URL=https://ALANADINIZ` ve `PRODUCTION=true` olmalıdır.
- `deploy/nginx.conf` içindeki `ALANADINIZ` değiştirilmelidir.
- Giriş, HTTPS açıldıktan sonra çalışır; çerez HTTP üzerinden gönderilmez.
