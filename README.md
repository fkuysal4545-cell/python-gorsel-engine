# Phlox Visual Studio — V10.0 Glass Studio

Phlox, Python 3.12 ve Pygame tabanlı modüler bir creative-coding stüdyosudur. V10.0 ile kontrol arayüzü tek Pygame penceresinin içine taşındı; ayrı DearPyGui penceresi kaldırıldı. Türkçe Windows fontları (Segoe UI / Arial) kullanılır. Sahneler, sinematik renk profilleri, atmosferler, fotoğraf efektleri ve kayıt araçları aynı Glassmorphism panelinden yönetilir.

## Kurulum

Windows 11 ve Python 3.12 önerilir.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -r requirements-media.txt
python run_engine.py
```

Tek tıkla kurulum ve EXE derlemesi için `KUR_VE_EXE_YAP.bat` dosyasını çalıştır. EXE `dist/PhloxStudio.exe` konumuna oluşturulur. Paketleme betiği Python modüllerini PyInstaller collect-all / collect-submodules ile toplar; `assets/` ve `presets/` veri olarak eklenir.

## V10.0 Glassmorphism kontrol paneli

TAB tuşu ana Pygame penceresinin sağ tarafında 440 px genişliğinde yarı saydam koyu cam paneli açar/kapatır. Panel ayrı pencere oluşturmaz. Panelde Türkçe karakterler için Windows Segoe UI / Arial fontları yüklenir. Panel açıkken fare olayları sahneye iletilmez; panelin dışındaki tıklamalar da sahneye geçmez. İçerik fare tekerleğiyle kaydırılır.

Beş sekme:

- **Sahneler:** Crimson Eye Bloom, Event Horizon Black Hole, Cyber Crawler, Liquid Chrome, Contour Reveal, Ocean Drive 1986, Glowing Lilies, Upside Down, Gotham Noir ve Titan Omnitrix.
- **Temalar:** Orijinal (Temasız), Blade Runner 2049, The Batman Noir, John Wick Neon, Dune (Arrakis), Matrix Reloaded, Cyberpunk Edgerunners, Oppenheimer IMAX, Sin City Noir, Ghost of Tsushima, Amber CRT, Blood Moon, Vaporwave Sunset, Arctic Frost, Retro GameBoy, Solar Flare ve Midnight Synth. LUT'lar 33³ renk küpü olarak önbelleğe alınır.
- **Efektler:** Yağmurlu Pencere Camı, Kim Asendorf Pixel Sorting, Bas Şok Dalgası, Canlı Kod Paneli, VHS Glitch, CRT Çizgileri, Bayer Dithering, Ping-Pong Tünel, GPU Shader, ASCII Modu, Otomatik Yönetmen, Kinetik Şarkı Sözleri ve Phlox Filigranı.
- **Atmosfer:** Kapalı, Derinlik Algılı Sinematik Kar, Gece Yağmuru & Su Sıçraması, Matrix Dijital Kod Yağmuru, Sıcak Köz & Ateş Kıvılcımları, Kozmik Yıldızlar & Meteorlar, Büyülü Ateşböcekleri & Bokeh, Hacimsel Işık Hüzmeleri, Sakura Yaprakları, Şimşekli Fırtına, Yüzen Kül Sisi ve Tron Siberpunk Izgara.
- **Kayıt:** Yatay/dikey kadraj, süre, çözünürlük, FPS, temiz kayıt, MP4 ve Wallpaper Engine yakalama kontrolleri.

## Sahneler ve efekt mimarisi

- **Event Horizon Black Hole:** ModernGL mevcutsa GLSL tabanlı ışık bükülmesi ve akresyon diski; uyumlu GL context açılamazsa sahne güvenli fallback durumuna geçer.
- **Crimson Eye Bloom:** NumPy tabanlı göz/iris alanı ve isteğe bağlı GLSL raymarch yolu. Karakter/renk eşleme verileri sahne başlatılırken önbelleğe alınır.
- **Cyber Crawler:** Sekiz bacaklı prosedürel robot; FABRIK ters kinematik çözücüsüyle eklem zincirlerini hedefe uydurur.
- **Ocean Drive 1986:** Neon günbatımı, perspektif yol, hareketli şeritler, palmiye silüetleri ve mini harita; OpenCV mevcutsa çizim hızlandırılır.
- **Glowing Lilies / Upside Down / Gotham Noir / Titan Omnitrix:** Parçacık, ışık, yağmur, yıldırım ve neon geometri katmanları.
- **Yağmurlu Pencere Camı:** GLSL shader kaynağı ve OpenCV remap tabanlı CPU uyumlu kırılma yolu.
- **Kim Asendorf Pixel Sorting:** Bas seviyesi eşik üstüne çıktığında parlak pikselleri dikey yönde kaydırır.
- **Bas Şok Dalgası:** Merkezden dışa yayılan kromatik sapma ve görüntü yer değiştirmesi.
- **Canlı Kod Paneli:** Etkin sahnenin veya seçili fotoğraf efektinin gerçek Python kaynak dosyasını satır numarası ve sözdizimi renkleriyle alt panelde gösterir. Kayıt temiz modu açıkken dışa aktarılan kareye eklenmez.

## Kısayollar

| Tuş / hareket | İşlev |
|---|---|
| TAB | Glassmorphism kontrol panelini aç / kapat |
| SPACE | Zaman çizelgesini duraklat / sürdür |
| F10 | Wallpaper Engine kaydını başlat / bitir |
| F11 | Kenarlıksız tam ekran önizlemesi |
| F12 | MP4 kaydını başlat / bitir |
| ESC | Uygulamadan çık |
| Fare tekerleği | Panel açıkken panel içeriğini kaydır |
| Sürükle-Bırak | Fotoğraf veya desteklenen dosyayı yükle |

Kayıt sırasında ekranın üst ortasında kırmızı **● KAYIT DEVAM EDİYOR** göstergesi ve geçen süre görünür. FFmpeg Windows'ta konsol penceresi açmadan çalıştırılır. F10 ikinci basışı, yayıncı zaten sonlandırma/işleme durumundaysa yeni bir kayıt başlatmaz.

## Performans ve GPU notları

Sahneler hedef FPS'i motor ayarından alır; ModernGL shader'ları yalnızca uygun OpenGL 3.3 context oluşturulabildiğinde GPU'da çalışır. Context yoksa ilgili sahne güvenli şekilde hata durumuna geçer veya CPU yolunu kullanır. OpenCV/NumPy efektleri CPU'da çalışır ve tam çözünürlükte maliyetlidir. 60 FPS bir hedef/kare sınırıdır; her sahnede, her çözünürlükte veya kayıt sırasında sabit 60 FPS garantisi değildir. RTX 4060'ın kullanılması tek başına CPU tabanlı NumPy işlemlerini GPU'ya taşımaz.

## Kayıt ve Wallpaper Engine

- F12 MP4 yakalamayı açıp kapatır.
- F10 Wallpaper Engine için `wallpaper.mp4`, `preview.gif` ve `project.json` çıktısı üretir.
- Süreli kayıtlar hedef kare sayısına ulaştığında otomatik kapanır.
- FFmpeg yoksa OpenCV codec yolu denenir; ses mux işlemi başarısız olursa video ve WAV yan dosyası korunur.
- Temiz kayıt etkin olduğunda kontrol HUD'ı, canlı kod paneli ve kayıt dışı bilgi katmanları çıktıdan çıkarılır.

## Eklentiler

EXE yanında bulunan `plugins/` klasörüne güvenilir kaynaktan alınmış Python eklentileri eklenebilir. Bir eklenti `Plugin(engine)` sınıfı veya `create_plugin(engine)` fabrikası sunmalı; `update(dt)` ve `draw(surface)` metotlarını sağlamalıdır. Python eklentileri tam kod çalıştırma yetkisine sahiptir; yalnızca güvendiğin dosyaları ekle.

## Test

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
python -m pytest -q
```

GitHub Actions Python 3.12 üzerinde headless CPU testlerini çalıştırır. CI; gerçek Windows EXE açılışını, RTX 4060 sürücü yolunu, GPU shader görüntüsünü, Windows ses loopback'ini veya hedef laptop FPS'ini kanıtlamaz. Bunlar Windows cihazında ayrıca kabul testinden geçirilmelidir.

## Teknik belgeler

- [Mimari ve modül haritası](docs/ARCHITECTURE.md)
- [Teknik standartlar](docs/TECHNICAL_STANDARDS.md)
- [Proje yol haritası](docs/PROJECT_ROADMAP.md)
- [İleri teknikler](docs/07_TICARI_VE_ILERI_TEKNIKLER.md)
- [Mühendislik öğrenimleri](docs/LEARNINGS.md)
