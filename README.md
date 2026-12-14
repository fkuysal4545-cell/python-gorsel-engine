# V14.1 Clean Studio

Sade Python/BAT başlatıcısı ve harici pencerenin saf istemci alanını 16:9 MP4'e kaydeden Wallpaper Engine video üreticisi.

## Kurulum

Python 3.12 önerilir.

    python -m pip install -r requirements.txt
    python run_engine.py

## Gerçek süreçte çalıştırma

Bir .py veya .bat dosyasını pencereye sürükleyin ya da O/DOSYA seçicisini kullanın. .py dosyası gerçek python.exe ile, .bat dosyası cmd.exe /d /c ile başlatılır. Her ikisi de kendi dosya klasöründe bağımsız süreç olarak çalışır. Pygame sanal ekranı ve monkeypatch kullanılmaz.

## Görsel bağlama

JPG, JPEG, PNG veya WEBP dosyasını .py/.bat dosyasından önce veya sonra bırakabilirsiniz. PHLOX_IMAGE_PATH ortam değişkeni aktarılır. Kaynakta sabit adı bulunan eksik yerel görseller seçilen fotoğrafla geçici olarak tamamlanır. Mevcut dosyaların üzerine yazılmaz; mutlak yollar ve proje klasörü dışına çıkan yollar kopyalanmaz.

## 16:9 sahne ve kayıt

- **16:9 COVER:** Harici pencerenin yalnızca client area içeriği alınır. GetClientRect ve ClientToScreen ile pencere çerçevesi ve başlık çubuğu dışarıda bırakılır. FFmpeg merkezi kırparak 1920x1080 veya 2560x1440 kadrajı tamamen doldurur.
- **ORANI KORU:** Kaynak en-boy oranı korunur; yatay tuvalde boş kalan alanlar siyah letterbox/pillarbox olur.
- **ZORLA 16:9:** Yalnızca .py dosyaları için kaynak dosyaya dokunmadan çalıştırma anında üst düzey W/WIDTH ve H/HEIGHT sabitleri 1920x1080 olarak AST üzerinden değiştirilir. Tuple atamaları da desteklenir. Dinamik hesaplanan ölçüler, farklı isimli sabitler veya BAT içindeki komutlar değiştirilmez.
- Varsayılan çıktı 1920x1080, 60 FPS hedefi ve H.264 MP4'tür. 2K seçeneği 2560x1440'tır.
- Kayıt başladığında kontrol çubuğu gizlenir. Kayıt yalnızca harici sahne penceresinin iç alanını içerir; başlık çubuğu, kenarlık ve Clean Studio kontrol barı videoya girmez.
- Sistem sesi SoundCard WASAPI loopback ile alınarak MP4'e AAC olarak eklenir. Çıktılar exports/ klasörüne kaydedilir.

Harici süreç görünür bir pencere oluşturmamışsa kayıt masaüstüne sessizce geri dönmez; açıklayıcı hata verir. 60 FPS FFmpeg'e verilen hedef değerdir, gerçek yakalama hızı sahnenin çizim hızı, Windows, GPU/CPU ve disk yüküne bağlıdır; sıfır gecikme veya her koşulda sabit 60 FPS garantisi yoktur.

## Kontroller

- O / DOSYA: .py veya .bat seç
- KLASÖR: klasörden main.py, run.py, app.py, start.bat veya run.bat seç
- GÖRSEL BAĞLA: bağlı fotoğrafla süreci yeniden başlat
- F10: kaydı başlat/durdur
- TAB: kontrol çubuğunu gizle/göster
- ESC: kaydı durdur veya uygulamadan çık

## EXE

Windows'ta KUR_VE_EXE_YAP.bat dosyasını çalıştırın. PyInstaller çıktısı dist/CleanStudio.exe olur. EXE sürümünde harici .py dosyası çalıştırmak için PATH üzerinden bulunabilen gerçek Python kurulumu gerekir.

Python ve BAT dosyaları çalıştırılabilir koddur. Yalnızca güvendiğiniz dosyaları açın; ayrı süreç kullanımı güvenlik sandbox'ı değildir.
