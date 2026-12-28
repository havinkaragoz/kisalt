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

## Sunucuya kurulum

Ubuntu 24.04 veya yenisi ve `sudo` yetkisi gerekir.

```
sudo apt update && sudo apt install -y git
git clone https://github.com/havinkaragoz/kisalt.git
cd kisalt
sudo bash deploy/kur.sh SUNUCU_ADRESI
```

`SUNUCU_ADRESI` yerine alan adı veya IP adresi yazılır:

- **Alan adı** (`ornek.com`): HTTPS de kurulur. Alan adı önceden sunucunun IP adresine yönlendirilmiş olmalıdır.
- **IP adresi** (`203.0.113.10`): site HTTP ile açılır. Şifreler ağda şifrelenmeden gider, bu yüzden yalnızca deneme için uygundur.

Sunucunun 80 ve 443 portları dışarıya açık olmalıdır.

Güncelleme için `kisalt` klasöründe şunlar çalıştırılır; hesaplar ve linkler korunur:

```
git pull
sudo bash deploy/kur.sh SUNUCU_ADRESI
```

Sorun çıkarsa loglar: `sudo journalctl -u kisalt -n 50`
