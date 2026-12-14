# V13.0 Clean Studio

Sade Python/Pygame oynatıcı ve Wallpaper Engine uyumlu MP4 üreticisi.

## Kurulum ve başlatma

Python 3.12 önerilir.

    python -m pip install -r requirements.txt
    python run_engine.py

Açılışta boş, karanlık pencere görünür. Bir .py dosyasını pencereye sürükleyin veya O tuşuyla seçin.

## Python dosyası arayüzleri

- grid(t, rows) + paint(chars, ink)
- render_frame(t): Pygame Surface, NumPy RGB/RGBA dizisi veya PIL görüntüsü döndürür.
- update(dt) + draw(surface)
- Bu fonksiyonları sunmayan dosyalar ayrı bir süreçte çalıştırılır. pygame.display.set_mode, flip ve update sanal yüzeye yönlendirilir; kareler ana pencereye aktarılır. Alt süreçteki pygame mixer kullanımı korunur.

Python dosyaları çalıştırılabilir koddur. Yalnızca güvendiğiniz dosyaları açın. Alt süreç kullanımı güvenlik sandbox'ı değildir; dosya işletim sistemi kaynaklarına erişebilir.

## Kontroller

- O: dosya seç
- TAB: kayıt barını gizle/göster
- F10: kaydı başlat/durdur
- ESC: kaydı durdur ve çık

Süre: 10 sn, 15 sn, 30 sn, 60 sn veya Manuel.
Kalite: 1080p 60FPS, 2K 60FPS veya Orijinal Boyut.

## Video çıktısı

Kayıtta yalnızca içerik yüzeyi kodlanır; arayüz ve sayaç videoya girmez. FFmpeg libx264, yuv420p, CRF 16, +faststart ve 60 FPS kullanır. Videolar exports klasörüne yazılır ve kayıt bitince klasör açılır. MP4 sessizdir; kaynak sürecin sesi sistemde çalabilir ancak videoya mikslenmez.

## EXE

Windows'ta KUR_VE_EXE_YAP.bat dosyasını çalıştırın veya PyInstaller kurup build_exe.py çalıştırın. Çıktı dist/CleanStudio.exe olur.

## Performans notu

Stüdyo döngüsü 60 FPS hedefler. Açılan dosyanın kendi çizim maliyeti, çözünürlüğü ve ses yükü gerçek kare hızını etkiler. Herhangi bir Python dosyası için sıfır takılma veya koşulsuz sabit 60 FPS garantisi verilemez.
