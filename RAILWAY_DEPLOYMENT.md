# Railway Deployment Rehberi

Bu dosya, CORG_16Bit_Mips_Simulator projesini Railway'e deploy etmek için gereken adımları içerir.

## Railway'de Yapılacaklar

### 1. Railway Hesabı Oluşturma ve Proje Başlatma

1. [Railway.app](https://railway.app) adresine gidin
2. "Start a New Project" butonuna tıklayın
3. "Deploy from GitHub repo" seçeneğini seçin
4. GitHub hesabınızı Railway'e bağlayın (gerekirse)
5. `Sey1tayd/CORG_16Bit_Mips_Simulator` reposunu seçin
6. "Deploy Now" butonuna tıklayın

### 2. Environment Variables (Ortam Değişkenleri) Ayarlama

Railway dashboard'da projenize gidin ve "Variables" sekmesine tıklayın. Aşağıdaki environment variable'ları ekleyin:

#### Gerekli Environment Variables:

1. **SECRET_KEY**: Django için güvenli bir secret key
   - Railway otomatik olarak generate edebilir veya siz şu komutu kullanarak oluşturabilirsiniz:
   ```python
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   - Name: `SECRET_KEY`
   - Value: (oluşturduğunuz secret key)

2. **DEBUG**: Production için False olmalı
   - Name: `DEBUG`
   - Value: `False`

3. **ALLOWED_HOSTS**: Railway'in otomatik oluşturduğu domain
   - Name: `ALLOWED_HOSTS`
   - Value: `.railway.app` (veya Railway'in size verdiği özel domain varsa onu ekleyin)
   - **Not**: Railway deploy ettikten sonra otomatik bir domain verecek, onu da ekleyebilirsiniz

### 3. Build ve Deploy Ayarları

Railway genellikle otomatik olarak şunları algılar:
- ✅ `Procfile` dosyasından web process'i bulur
- ✅ `requirements.txt` dosyasından Python bağımlılıklarını yükler
- ✅ `runtime.txt` dosyasından Python versiyonunu okur

Eğer otomatik algılamazsa:

1. **Settings** sekmesine gidin
2. **Build Command**: Boş bırakın (Railway otomatik yükler)
3. **Start Command**: `web: daphne -b 0.0.0.0 -p $PORT sim_django.asgi:application` (Procfile'da zaten var)

### 4. Static Files İçin Ek Ayarlar

Eğer static dosyalar için sorun yaşarsanız:

1. `requirements.txt` dosyasına şunu ekleyin (opsiyonel, Django zaten içinde):
   ```
   whitenoise==6.6.0
   ```

2. `sim_django/settings.py` dosyasına `MIDDLEWARE` listesine şunu ekleyin (gerekirse):
   ```python
   'whitenoise.middleware.WhiteNoiseMiddleware',
   ```

### 5. Deploy Sonrası Kontrol

1. Deploy tamamlandıktan sonra, Railway size bir URL verecek (örn: `https://your-app.railway.app`)
2. Bu URL'ye giderek uygulamanızın çalıştığını kontrol edin
3. Eğer hata alırsanız, Railway dashboard'da "Logs" sekmesinden logları kontrol edin

### 6. Custom Domain (Opsiyonel)

Eğer kendi domain'inizi kullanmak isterseniz:

1. Railway dashboard'da **Settings** sekmesine gidin
2. **Domains** bölümüne gidin
3. **Custom Domain** ekleyin
4. DNS ayarlarını domain sağlayıcınızda yapın (Railway size talimatları verecek)

## Önemli Notlar

- ⚠️ **SECRET_KEY**: Production'da mutlaka güvenli bir secret key kullanın
- ⚠️ **DEBUG**: Production'da `False` olmalı
- ⚠️ **Database**: Bu proje SQLite kullanıyor, Railway'de kalıcı storage için PostgreSQL eklemeyi düşünebilirsiniz (şu an gerekli değil)
- ⚠️ **Port**: Railway `$PORT` environment variable'ını kullanır, Procfile'da bunu kullandık

## Troubleshooting (Sorun Giderme)

### Deploy başarısız oluyorsa:
1. Logları kontrol edin (Railway dashboard → Logs)
2. `requirements.txt` dosyasının doğru olduğundan emin olun
3. Python versiyonunun `runtime.txt`'de belirtildiğinden emin olun

### Uygulama çalışmıyorsa:
1. Environment variable'ların doğru ayarlandığından emin olun
2. `ALLOWED_HOSTS` değişkenine Railway domain'inizi eklediğinizden emin olun
3. Logları kontrol edin

### Static files yüklenmiyorsa:
1. `STATIC_ROOT` ayarının doğru olduğundan emin olun
2. WhiteNoise middleware'i eklemeyi deneyin (yukarıda belirtildiği gibi)

## Hızlı Başlangıç Özeti

1. ✅ Railway'e gidin ve GitHub repo'nuzu bağlayın
2. ✅ Environment variables ekleyin: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=.railway.app`
3. ✅ Railway otomatik olarak deploy edecek
4. ✅ Deploy tamamlandıktan sonra URL'yi kontrol edin

Sorularınız için Railway dokümantasyonunu ziyaret edin: https://docs.railway.app

