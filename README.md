# Phlox Visual Studio — V8.0 Pro

Phlox, Python 3.12 ve Pygame tabanlı modüler creative-coding stüdyosudur. V7.0 Pro; gerçek zamanlı görsel sahneler, ses reaktivitesi, medya efektleri, JSON presetler, Wallpaper Engine yayınlama ve MP4 dışa aktarımı içerir.

## Kurulum

Windows 11 ve Python 3.12 önerilir.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -r requirements-media.txt
python assets/download_fonts.py
python -m scenes.master_showcase
```

Tek tıkla kurulum ve EXE derlemesi için `KUR_VE_EXE_YAP.bat` dosyasına çift tıkla. Oluşan uygulama `dist/PhloxStudio.exe` konumundadır.

## Kısayollar ve fare kontrolleri

| Tuş / hareket | İşlev |
|---|---|
| TAB | Beş sekmeli kontrol panelini aç / kapat |
| SPACE | Zaman çizelgesini duraklat / sürdür |
| F10 | Wallpaper Engine paketini başlat / bitir |
| F11 | Kenarlıksız tam ekran önizlemesi |
| F12 | MP4 kaydını başlat / bitir |
| ESC | Uygulamadan çık |
| Fare tekerleği | Desteklenen medya önizlemesinde yakınlaştır / uzaklaştır |
| Sürükle-Bırak | Görsel veya JSON preset yükle |

Sahne, tema, efekt, atmosfer ve kayıt tercihleri için harf kısayolu gerekmez; TAB panelindeki sekmeler ve anahtarlar kullanılır.

## Beş sekmeli Frosted Glass kontrol paneli

- **Sahneler:** Master Showcase, Contour Reveal, Fraktal Doğa, ASCII Eye ve plugins/ klasöründeki eklentiler.
- **Temalar:** Cyberpunk Neon, Gothic Noir, Matrix Terminal, Amber CRT, Vaporwave Sunset, Arctic Frost, Blood Moon, Retro GameBoy, Solar Flare ve Midnight Synth.
- **Efekt & Atmosfer:** Dokuz efekt anahtarı ve Kapalı, Loş Kar, Siberpunk Yağmur, Matrix Dijital Yağmuru, Ateş Kıvılcımları, Kozmik Yıldızlar, Büyülü Ateşböcekleri, Sinematik Işık Hüzmeleri, Sakura / Kızıl Yapraklar, Şimşek ve Fırtına modları.
- **Kayıt & Dışa Aktar:** Yatay 16:9 PC / Dikey 9:16 Reels-TikTok, 12/20/30/60 saniye veya Manuel, 720p/1080p/2K/4K, 30/60 FPS, temiz kayıt, görsel/preset seçimi, MP4 ve Wallpaper Engine çıktısı.
- **Galeri:** Sahne önizlemeleri vault/ klasörüne küçük resim ve JSON ayar dosyasıyla kaydedilir. Kartı seçerek sahneyi, tema/atmosfer/efektleri, seed'i ve varsa görsel yolunu geri yükleyebilir; kartı sil butonu veya sağ tıkla kaldırabilirsin.

Panel, sahne görüntüsünün düşük çözünürlükte küçültülüp yeniden büyütülmesiyle elde edilen gerçek zamanlı yumuşatılmış arka planı, koyu yarı saydam katmanı, ince kenarlığı ve toggle anahtarlarını kullanır.


## V6.3 Phlox Studio UI, Gallery Vault ve paketleme

- Pencere başlığı `Phlox Visual Studio // V6.3` olarak ayarlanır.
- core/gallery.py sahne önizlemesini thumb.png ve tüm sahne ayarlarını scene.json olarak vault/<kayıt>/ içine yazar. EXE derlemesi PhloxStudio.exe yanında vault/ klasörünü oluşturur.
- Çok boyutlu neon geometrik ICO, `assets/generate_icon.py` tarafından Pillow ile oluşturulur ve `assets/phlox_icon.ico` olarak kaydedilir.
- Pencere ikonu Pygame'e yüklenir; TAB panelinde beş sekmeli buzlu cam kontrol arayüzü ve açılıp kapanabilen Engine by Phlox imzası bulunur.
- `core/ffmpeg_utils.py`, önce `imageio_ffmpeg.get_ffmpeg_exe()`, sonra PATH FFmpeg yolunu dener.
- `run_engine.py`, konsolsuz PyInstaller modunda stdout/stderr None ise güvenli stream sağlar.
- `build_exe.py`, `PhloxStudio.exe` üretir ve pygame, numpy, OpenCV, soundcard, WinRT, ModernGL, imageio-ffmpeg ve syncedlyrics verilerini toplamayı dener.
- `KUR_VE_EXE_YAP.bat`, Python 3.12 için bilinen kurulum yolunu; ardından `py -3.12` veya `python` komutunu kullanır.

## V6.3 performans hattı

- Canlı sahneler mantıksal önizleme yüzeyinde çizilir: yatay 960x540, dikey 540x960. F11 tam ekranda da sahne bu düşük çözünürlükte render edilir ve ekrana ölçeklenir.
- F10/F12 çıktısı, seçilen 720p/1080p/2K/4K çözünürlüğe kayıt sırasında yükseltilir; kayıt çözünürlüğü önizleme çözünürlüğünü değiştirmez.
- Ekran modu DOUBLEBUF ile açılır; desteklenmezse güvenli standart moda düşer. MP4 dışa aktarımı hedef Surface ve NumPy kare tamponunu tekrar kullanır.
- Master Showcase parçacık dönüşümleri, medya görsel ölçekleme/optik zinciri, HUD/şarkı sözü metinleri ve buzlu cam blur işlemi için önbellek veya ayrılmış tamponlar kullanılır.
- 60 FPS bir hedef üst sınırdır; 4K/60 FPS kodlama, GPU sürücüsü, sahne ve FFmpeg ayarlarına göre değişir. CI testleri gerçek laptop FPS ölçümü değildir.

## Kayıt ayarları

TAB > Kayıt & Dışa Aktar sekmesinde kadraj, temiz kayıt, 12/20/30/60 saniye veya Manuel süre, 720p/1080p/2K/4K kalite ve 30/60 FPS seçilir. Canlı sahne yatayda 960x540, dikeyde 540x960 mantıksal çözünürlükte işlenir; F11 tam ekranda bu yüzey ekrana ölçeklenir. Kayıt seçilen çözünürlüğe yükseltilir.  MP4 ve Wallpaper Engine çıktısı seçilen yönü korur. Ayarlar `settings.json` içine kaydedilir. Temiz kayıt açıkken Master Showcase HUD, FPS ve kod açıklama panelini dışa aktarılan görüntüden çıkarır. Süreli MP4 kayıtları hedef kare sayısına ulaşınca otomatik kapanır.

Not: Manuel MP4 kaydı F12 ile başlatılıp tekrar F12 ile bitirilir. Sistem sesi loopback kaydı desteklenen Windows ses cihazına bağlıdır.

## Wallpaper Engine

F10 seçili süre/kalite/FPS ayarlarıyla sahne yakalar ve `wallpaper_release/<scene>/` içine `wallpaper.mp4`, `preview.gif` ve Phlox üretici bilgili `project.json` yazar. FFmpeg varsa H.264 kodlama kullanılır; yoksa OpenCV codec fallback denenir.

## Dinamik eklentiler (.exe sonrası)

`PhloxStudio.exe` ile aynı klasörde `plugins/` dizini bulunur. Yeni bir efekt eklemek için bu klasöre tek bir `.py` dosyası kopyala ve uygulamayı yeniden başlat; eklenti TAB kontrol panelindeki **Sahneler > Harici Eklentiler** bölümünde otomatik görünür. Anahtarı açınca eklenti çalışır. Eklenti dosyası `Plugin` sınıfı sağlamalı; sınıf `__init__(engine)`, `update(dt)` ve `draw(surface)` metotlarını içermelidir. İsteğe bağlı olarak `name` özelliği ve `create_plugin(engine)` fabrika fonksiyonu kullanılabilir. Hatalı eklenti uygulamayı kapatmaz; hata kaydedilir ve diğer eklentiler yüklenmeye devam eder. Örnek: `plugins/ornek_efekt_nabiz.py`. EXE derleme betiği `plugins/*.py` dosyalarını `dist/plugins/` klasörüne kopyalar.

## V6 modülleri

- `audio/stem_separator.py`: DRUMS/BASS/VOCALS/MELODY kontrol sinyalleri. Bunlar frekans bantlarından türetilen yaratıcı kontrol değerleridir; ML tabanlı gerçek kaynak izolasyonu değildir.
- `audio/lyrics_hud.py`: LRC ayrıştırma ve isteğe bağlı syncedlyrics araması. Gerçek Spotify playback konumu sağlanmadığında senkronizasyon yaklaşık çalışır.
- `core/presets.py`: JSON preset yükleme/doğrulama/dışa aktarma; örnekler `presets/` içinde.
- `core/auto_director.py`: ses kontrol değerlerinden kamera ve efekt parametreleri.
- `effects/fractals.py`, `scenes/sahne_fraktal.py`: L-System ve Mandelbulb tabanlı fraktal sahne.
- `scenes/sahne_ascii_eye.py`: NumPy vektörize 3D göz/iris gölgelendirmesi, yumuşak fare takibi, otomatik göz kırpma ve amber ASCII rampası. TAB > Sahneler üzerinden erişilir; F12 MP4 kaydını kullanır.
- `core/studio.py`: kalıcı ayarlar, PyInstaller resource path, beş sekmeli panel ve iki karede bir yenilenen blur önbelleği.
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

## V7.0 Pro — görüntüleme ve görsel kalite hattı

- İlk açılış artık görsel odaklı karşılama ekranıdır; sürükle-bırak veya tıklama ile fotoğraf seçilir ve görsel tüm tuvali kaplar. `O` dosya seçiciyi, `A` yüksek yoğunluklu ASCII dönüşümünü açar/kapatır.
- `assets/download_fonts.py`, Google Fonts kaynaklarından Inter ve JetBrains Mono TTF dosyalarını derleme sırasında indirir. Ağ erişimi yoksa uygulama güvenli Pygame font yedeğine döner. Font lisansları OFL kapsamındadır.
- ASCII dönüştürücü 6x8 hücreli, yüksek yoğunluklu karakter rampası, gama kontrollü parlaklık eşleme ve hücre başına RGB renk kullanır.
- On tema için 33³ RGB renk küpü önbelleğe alınır; fotoğraf piksellerine trilinear interpolasyonla 3D Color Grading LUT uygulanır. Gölge/orta ton/highlight eşleme, kontrast ve renk doygunluğu tüm görseli dönüştürür.
- Contour Reveal, Canny kenar haritasını morfolojik iskelet inceltmesinden geçirir ve tek piksel ridge çizgilerini izler.
- ASCII Eye, ModernGL mevcutsa gerçek GLSL küre kesişimi, radyal iris lifleri, pupil çukuru, kapak açıklığı ve diffuse/specular aydınlatmalı raymarched görseli ASCII'ye dönüştürür. GPU context açılamazsa CPU fallback korunur.
- GPU post-process vertex shader'ı OpenGL doku koordinatındaki Y eksenini açıkça ters çevirir.
- Spotify/Windows medya kartı buzlu cam panel, metin hiyerarşisi ve Windows zaman çizelgesi verisi mevcutsa gerçek ilerleme göstergesi kullanır.
- Pencere yeniden boyutlandırılabilir; mantıksal önizleme çözünürlüğü sabit tutulur ve ekrana ölçeklenir.

### V7.0 doğrulama sınırları

Headless CI; renk dönüşümlerini, ASCII çizimini, Canny inceltme çıktısını ve shader kaynak sözleşmelerini test eder. CI ortamı Windows WGL sürücüsünü veya RTX 4060 shader performansını çalıştırmaz. Gerçek GPU görüntüsü, DPI/çoklu monitör davranışı ve görsel kalite MSI Katana üzerinde kabul testinden geçirilmelidir.

## V8.0 Pro — Studio interaction and visual quality

- The studio deck uses five compact tabs and a 520 px maximum width. Pointer capture isolates every click and drag inside the panel from the active scene.
- Scene cards toggle the active scene off and return to the image-first Welcome workspace; the dedicated Ana Ekrana Dön action does the same.
- The legacy Master Showcase metaball renderer is removed from the active studio scene picker and render path. The placeholder pulse plugin has been deleted.
- Fractal Nature contains four supersampled Pillow renderers: golden-angle branching tree, Koch snow crystal, recursive lightning arcs and radial sacred-geometry mandala. Modes 1–4 switch the renderer.
- Contour Reveal combines a one-pixel Canny skeleton trace with two Gaussian bloom radii and a sharp core.
- ASCII Eye now displays the GLSL ellipsoid-SDF raymarched eyeball directly. The CPU fallback is a full-color raster, not a wall of ASCII characters.
- Atmospheric overlays render at 2x resolution and are downsampled for smoother antialiased alpha edges.
- Theme grading uses a cached 33³ RGB LUT with a filmic toe/shoulder curve and theme split-toning. These are film-inspired looks, not copied proprietary Kodak/DaVinci LUT assets.
- The custom Pygame UI uses event capture rather than pygame_gui: mouse-down inside the sidebar captures the gesture through mouse-up and never forwards it to the scene.


## V9.0 Ultimate Studio — staged rebuild

The `v9-ultimate-studio-rebuild` branch adds a DearPyGui native control viewport, 15 generated 33³ color-grading LUTs, 12 supersampled atmosphere modes, a NumPy/OpenCV image-effect pipeline, GLSL black-hole and liquid-chrome scenes, a FABRIK crawler, and a Canny contour scene. TAB opens the DearPyGui control viewport when the optional dependency is installed; if native UI initialization fails, the existing Pygame control menu remains available as a recovery path.

Install the standard dependencies with `python -m pip install -r requirements.txt`. The ModernGL shader scenes require `python -m pip install -r requirements-media.txt` and a compatible OpenGL driver. CPU image effects are optional and may reduce preview frame rate at high resolutions; 60 FPS is not guaranteed by CI. Windows GPU, DearPyGui window behavior, FFmpeg capture, and visual quality require a target-machine acceptance test.
