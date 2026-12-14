# V13.1 Clean Studio

Sade Python/Pygame oynatıcı ve Wallpaper Engine uyumlu MP4 üreticisi.

## Kurulum ve başlatma

Python 3.12 önerilir.

    python -m pip install -r requirements.txt
    python run_engine.py

Boş karanlık pencereye bir .py dosyası sürükleyin veya O tuşuyla seçin. Klasör düğmesi, klasördeki main.py, run.py veya app.py dosyasını; bunlar yoksa en büyük .py dosyasını başlatır.

## Çok dosyalı projeler

Seçilen .py dosyasının klasörü sahne çalışırken çalışma dizini (cwd) ve sys.path başı olur. Böylece yanındaki Python modülleri ve göreli dosyalar bulunabilir. Klasör taraması .git, sanal ortamlar, build/dist, node_modules ve önbellek klasörlerini atlar.

## Görsel bağlama

Çalışan sahneye JPG, JPEG, PNG veya WEBP sürükleyin ya da GÖRSEL BAĞLA düğmesini kullanın. Yeni görsel PHLOX_IMAGE_PATH ortam değişkenine yazılır; IMAGE_PATH, IMG_PATH, PHOTO_PATH ve SOURCE_IMAGE isimli modül değişkenleri varsa güncellenir ve sahne yeniden başlatılır. Var olmayan görsel dosya yolları için pygame.image.load ve dosya açma çağrıları bağlı görsele yönlendirilir.

## Python dosyası arayüzleri

- grid(t, rows) + paint(chars, ink)
- render_frame(t): Pygame Surface, NumPy RGB/RGBA dizisi veya PIL görüntüsü döndürür.
- update(dt) + draw(surface)
- Bu fonksiyonları sunmayan dosyalar ayrı süreçte çalıştırılır. pygame.display.set_mode, flip ve update sanal yüzeye yönlendirilir; kareler ana pencereye aktarılır. Alt süreçteki pygame mixer kullanımı korunur.

Python dosyaları çalıştırılabilir koddur. Yalnızca güvendiğiniz dosyaları açın. Ayrı süreç kullanımı güvenlik sandbox'ı değildir; dosya işletim sistemi kaynaklarına erişebilir.

## Kontroller

- O: dosya seç
- Klasör: proje klasöründen giriş dosyasını bul
- Görsel Bağla: çalışan projeye görsel ver
- TAB: kayıt barını gizle/göster
- F10: kaydı başlat/durdur
- ESC: kaydı durdur ve çık

Süre: 10 sn, 15 sn, 30 sn, 60 sn veya Manuel.
Kalite: 1080p 60FPS, 2K 60FPS veya Orijinal Boyut.
Ses: Açık seçildiğinde Windows varsayılan hoparlör çıkışının WASAPI loopback kaydı denenir.

## Video ve ses çıktısı

Kayıtta yalnızca içerik yüzeyi kodlanır; arayüz ve sayaç videoya girmez. FFmpeg libx264, yuv420p, CRF 16, +faststart ve 60 FPS kullanır. Videolar exports klasörüne yazılır ve kayıt bitince klasör açılır.

Ses yakalama, SoundCard ile varsayılan Windows ses çıkışından loopback üzerinden alınır ve kayıt sonunda AAC olarak MP4'e mikslenir. Ses aygıtı, loopback sürücüsü veya izin bulunamazsa video sessiz olarak korunur. Ses kaydı her sistemde garanti edilemez; uygulama aygıtı kullanılamadığında sessiz MP4 üretir.

## EXE

Windows'ta KUR_VE_EXE_YAP.bat dosyasını çalıştırın veya PyInstaller kurup build_exe.py çalıştırın. Çıktı dist/CleanStudio.exe olur.

## Performans notu

Stüdyo döngüsü 60 FPS hedefler. Açılan dosyanın kendi çizim maliyeti, çözünürlüğü ve ses yükü gerçek kare hızını etkiler. Herhangi bir Python dosyası için sıfır takılma veya koşulsuz sabit 60 FPS garantisi verilemez.
