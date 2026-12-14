# Phlox Visual Studio — V6.1 Release

Phlox, Python 3.12 ve Pygame tabanlı modüler creative-coding stüdyosudur. V6.1; gerçek zamanlı görsel sahneler, ses reaktivitesi, medya efektleri, JSON presetler, Wallpaper Engine yayınlama ve MP4 dışa aktarımı içerir.

## Kurulum

Windows 11 ve Python 3.12 önerilir.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -r requirements-media.txt
python -m scenes.master_showcase
```

Tek tıkla kurulum ve EXE derlemesi için `KUR_VE_EXE_YAP.bat` dosyasına çift tıkla. Oluşan uygulama `dist/PhloxStudio.exe` konumundadır.

## Kısayollar ve fare kontrolleri

| Tuş / hareket | İşlev |
|---|---|
| TAB | Fareyle kontrol panelini aç / kapat |
| I | ASCII Eye ters ton modunu aç / kapat |
| R | Contour Reveal animasyonunu baştan başlat |
| W | Engine by Phlox filigranını aç / kapat |
| N | Medya kar efektini aç / kapat |
| F5 | Yeni rastgele seed |
| F9 | Ping-pong görüntü geri beslemesini aç / kapat |
| F10 | Wallpaper Engine paketi yakalamayı başlat / bitir |
| F11 | Kenarlıksız masaüstü önizlemesi |
| F12 | MP4 kaydını başlat / bitir |
| SPACE | Zaman çizelgesini duraklat / sürdür |
| ESC | Uygulamadan çık |
| Fare tekerleği | Medya önizlemesinde yakınlaştır / uzaklaştır |
| Sürükle-Bırak | Görsel veya JSON preset yükle |
| M / L | Otomatik Yönetmen / Kinetik Şarkı Sözleri |
| D / G / V / H | Bayer / Glitch / VHS / GPU shader |
| A / P / T | ASCII / medya post efekti / tema değiştir |


## V6.1 Phlox marka ve paketleme

- Pencere başlığı `Phlox Visual Studio // V6.0` olarak ayarlanır.
- Çok boyutlu neon geometrik ICO, `assets/generate_icon.py` tarafından Pillow ile oluşturulur ve `assets/phlox_icon.ico` olarak kaydedilir.
- Pencere ikonu Pygame'e yüklenir; TAB menüsünde PHLOX VISUAL STUDIO başlığı ve açılıp kapanabilen Engine by Phlox imzası bulunur.
- `core/ffmpeg_utils.py`, önce `imageio_ffmpeg.get_ffmpeg_exe()`, sonra PATH FFmpeg yolunu dener.
- `run_engine.py`, konsolsuz PyInstaller modunda stdout/stderr None ise güvenli stream sağlar.
- `build_exe.py`, `PhloxStudio.exe` üretir ve pygame, numpy, OpenCV, soundcard, WinRT, ModernGL, imageio-ffmpeg ve syncedlyrics verilerini toplamayı dener.
- `KUR_VE_EXE_YAP.bat`, Python 3.12 için bilinen kurulum yolunu; ardından `py -3.12` veya `python` komutunu kullanır.

## Kayıt ayarları

TAB menüsünde temiz kayıt, 12/20/30/60 saniye veya Manuel süre, 720p/1080p/2K/4K kalite, 30/60 FPS, Fill/Fit ve ses kaynağı tercihi bulunur. Ayarlar `settings.json` içine kaydedilir. Temiz kayıt açıkken Master Showcase HUD, FPS ve kod açıklama panelini dışa aktarılan görüntüden çıkarır. Süreli MP4 kayıtları hedef kare sayısına ulaşınca otomatik kapanır.

Not: Manuel MP4 kaydı F12 ile başlatılıp tekrar F12 ile bitirilir. Sistem sesi loopback kaydı desteklenen Windows ses cihazına bağlıdır. Ses kaynağı menüsündeki Mikrofon/Oto-Ritim tercihlerinin kaynak yönlendirmesi bu sürümde henüz ayrı capture backend'lerine bağlanmış değildir.

## Wallpaper Engine

F10 seçili süre/kalite/FPS ayarlarıyla sahne yakalar ve `wallpaper_release/<scene>/` içine `wallpaper.mp4`, `preview.gif` ve Phlox üretici bilgili `project.json` yazar. FFmpeg varsa H.264 kodlama kullanılır; yoksa OpenCV codec fallback denenir.

## Dinamik eklentiler (.exe sonrası)

`PhloxStudio.exe` ile aynı klasörde `plugins/` dizini bulunur. Yeni bir efekt eklemek için bu klasöre tek bir `.py` dosyası kopyala ve uygulamayı yeniden başlat; eklenti TAB kontrol panelindeki **EKLENTİLER** bölümünde otomatik görünür. Kutucuğu işaretleyince efekt çalışır. Eklenti dosyası `Plugin` sınıfı sağlamalı; sınıf `__init__(engine)`, `update(dt)` ve `draw(surface)` metotlarını içermelidir. İsteğe bağlı olarak `name` özelliği ve `create_plugin(engine)` fabrika fonksiyonu kullanılabilir. Hatalı eklenti uygulamayı kapatmaz; hata kaydedilir ve diğer eklentiler yüklenmeye devam eder. Örnek: `plugins/ornek_efekt_nabiz.py`. EXE derleme betiği `plugins/*.py` dosyalarını `dist/plugins/` klasörüne kopyalar.

## V6 modülleri

- `audio/stem_separator.py`: DRUMS/BASS/VOCALS/MELODY kontrol sinyalleri. Bunlar frekans bantlarından türetilen yaratıcı kontrol değerleridir; ML tabanlı gerçek kaynak izolasyonu değildir.
- `audio/lyrics_hud.py`: LRC ayrıştırma ve isteğe bağlı syncedlyrics araması. Gerçek Spotify playback konumu sağlanmadığında senkronizasyon yaklaşık çalışır.
- `core/presets.py`: JSON preset yükleme/doğrulama/dışa aktarma; örnekler `presets/` içinde.
- `core/auto_director.py`: ses kontrol değerlerinden kamera ve efekt parametreleri.
- `effects/fractals.py`, `scenes/sahne_fraktal.py`: L-System ve Mandelbulb tabanlı fraktal sahne.
- `scenes/sahne_ascii_eye.py`: NumPy vektörize 3D göz/iris gölgelendirmesi, yumuşak fare takibi, otomatik göz kırpma, amber ASCII rampası ve I ile ters ton modu. TAB > Sahne Değiştir üzerinden erişilir; F10/F12 motor kayıt akışını kullanır.
- `core/studio.py`: kalıcı ayarlar ve PyInstaller resource path.
- `core/exporter.py`: kare/FPS tabanlı MP4 ve FFmpeg ses mux.

## Test

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
python -m pytest -q
```

GitHub Actions headless CPU testlerini Python 3.12 üzerinde çalıştırır. Gerçek Windows loopback, Spotify/WinRT, OpenGL sürücüsü, FFmpeg codec ve hedef laptopta FPS kabul testleri fiziksel Windows cihazında yapılmalıdır. CI başarısı tek başına EXE'nin hedef cihazda çalıştığını veya 60 FPS sağladığını kanıtlamaz.

## Teknik belgeler

- [Mimari ve modül haritası](docs/ARCHITECTURE.md)
- [V5 mimari geçmişi](docs/ARCHITECTURE_V5_HISTORY.md)
- [Teknik standartlar](docs/TECHNICAL_STANDARDS.md)
- [Proje yol haritası](docs/PROJECT_ROADMAP.md)
- [İleri teknikler ve yaratıcı kodlama rehberi](docs/07_TICARI_VE_ILERI_TEKNIKLER.md)
- [Mühendislik öğrenimleri ve sürüm notları](docs/LEARNINGS.md)
