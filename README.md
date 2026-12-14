# Phlox Visual Studio — V6.1 Release

Modüler Python/Pygame creative-coding motoru. V6.0 Studio Edition; loopback ses analizi, Windows medya HUD, isteğe bağlı ModernGL shader, sesli MP4 dışa aktarımı, medya efektleri, 3D tel kafes ve CPU SDF metaball katmanlarını bir araya getirir.

## Kurulum

Windows 11 ve Python 3.12 önerilir.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -r requirements-media.txt
python -m scenes.master_showcase
```

Temel kurulumda donanım bağımlılıkları yoksa CPU/headless fallback kullanılır. Windows loopback için soundcard; GPU shader için ModernGL ve çalışan OpenGL 3.3 context gerekir. Windows medya oturumu için uyumlu WinRT paketleri gerekir. `imageio-ffmpeg` paketinin gömülü FFmpeg ikilisi önceliklidir; bulunamazsa PATH üzerindeki FFmpeg denenir. H.264 video + AAC ses mux edilir. FFmpeg yoksa OpenCV video ve WAV sidecar üretilir.

Konsolsuz başlatmak için `baslat.bat` dosyasına çift tıkla.

## Entegrasyon mimarisi

- `audio/loopback.py`: ses çıkışını daemon worker üzerinde yakalar ve PCM bloklarını `SpectralFluxOnset` analizine yollar.
- `audio/media_hud.py`: Windows GlobalSystemMediaTransportControls oturumunu arka plan asyncio döngüsünden sorgular.
- `effects/shaders.py`: GLSL CRT/bloom fullscreen pass; context veya shader hatasında CPU post zinciri kalır.
- `core/exporter.py`: kare sayısı/FPS zaman tabanlı video üretir, loopback PCM'yi WAV'a yazar ve FFmpeg ile AAC mux uygular.
- `core/media_loader.py`: JPG/PNG/GIF, ASCII dönüşümü, kar parçacıkları ve scanline post işlemleri.
- `effects/sdf.py`: smooth-min SDF metaball alanı ve düşük çözünürlüklü CPU raymarch.
- `core/engine.py`: near-plane clipping destekli 3D mesh projeksiyonu.

## Kısayollar

| Tuş | İşlev |
|---|---|
| F5 | Yeni seed |
| TAB | Ekran içi Studio menüsü |
| M | Otomatik müzik yönetmeni |
| L | Kinetik söz HUD |
| S | Paylaşılabilir JSON preset dışa aktar |
| F9 | Feedback |
| F10 | Wallpaper Engine yayın paketi üret |
| F11 | Kenarlıksız masaüstü önizleme |
| F11 | Kenarlıksız masaüstü önizleme |
| F12 | MP4 kaydını başlat / bitir |
| T | Tema değiştir |
| D | Bayer dithering |
| G | Ses onset tetiklemeli glitch |
| V | VHS |
| H | GPU shader katmanını aç/kapat |
| A | Sürükle-bırak medyada ASCII aç/kapat |
| N | Medya kar yağışını aç/kapat |
| P | Medya post-processing aç/kapat |

Görsel dosyayı vitrin penceresine sürükleyip bırak: JPG, PNG ve GIF desteklenir.

## Wallpaper Engine yayını

Herhangi bir sahne açıkken F10'a bas. Motor 1920×1080 / 60 FPS hedefiyle 12 saniye kare yakalar; son 1,5 saniyeyi ilk 1,5 saniyeyle üst üste bindiren çapraz geçiş nedeniyle çıktı yaklaşık 10,5 saniyelik kesintisiz döngü olur ve `wallpaper_release/<sahne_adi>/` içine `wallpaper.mp4`, 20 MB altı `preview.gif` ve `project.json` yazar. FFmpeg varsa H.264, yoksa OpenCV MP4 codec kullanılır. F11 kenarlıksız masaüstü önizlemesini açıp kapatır.

## Neon Contour Reveal

`python -m scenes.sahne_contour_reveal` komutuyla sahneyi başlat. JPG/PNG fotoğrafını pencereye sürükle; 0–7 saniye kontur çizimi, 7–13 saniye turkuaz/yeşil/mor dolgu, 13–18 saniye shimmer ve nefes animasyonu, 14. saniyeden itibaren alıntı/kod paneli oynar. R zaman çizelgesini başa sarar.
| SPACE | Timeline duraklat / devam |
| ESC | Çıkış |

## Test

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
python -m pytest -q
```

GitHub Actions aynı headless CPU testlerini Python 3.12 üzerinde çalıştırır.

## V6.1 Release — Phlox

- `audio/stem_separator.py`: gerçek zamanlı FFT çok bantlı enerji kontrol sinyalleri üretir. DRUMS/BASS/VOCALS/MELODY yaratıcı kontrol kanallarıdır; bu modül kaynak ayıran ML tabanlı gerçek stem separation değildir.
- `audio/lyrics_hud.py`: LRC ayrıştırma, isteğe bağlı `syncedlyrics` araması ve kinetik parçacık tipografisi. Windows medya oturumundan playback position alınmadığı için senkronizasyon yaklaşık yerel saatle ilerler.
- `core/presets.py`: JSON preset doğrulama, yükleme ve dışa aktarma. Üç örnek `presets/` klasöründedir; JSON dosyasını pencereye sürükleyip bırak.
- `core/auto_director.py`: stem kanallarından kamera, glitch, tünel ve parçacık parametreleri üretir.
- `effects/fractals.py` ve `scenes/sahne_fraktal.py`: L-system büyümesi ve düşük çözünürlüklü Mandelbulb kesiti.
- `core/studio.py`: TAB menüsü, kalıcı `settings.json` ve PyInstaller `resource_path()`.
- `build_exe.py`: Windows'ta `python build_exe.py
```

Tek tıkla kurulum/derleme için proje kökündeki `KUR_VE_EXE_YAP.bat` dosyasını çalıştır. Sonuç `dist/PhloxStudio.exe` olur.

```powershell
python build_exe.py` ile `dist/PhloxStudio.exe` üretir. Build sırasında Pillow ile çok boyutlu neon Phlox ICO ikonu oluşturulur.

## V6.1 tek tıkla Windows kurulumu ve derleme

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install -r requirements-media.txt
python -m scenes.master_showcase
python build_exe.py
```

Stem kanalları çok bantlı FFT kontrol sinyalleridir; gerçek vokal/enstrüman ayırımı için ek bir ML modeli gerekir. Kinetik sözlerin Spotify playback timestamp'i ile kilitlenmesi medya sağlayıcısının konum API'sine bağlıdır. Paketlenmiş exe için ses, WinRT, OpenGL ve FFmpeg entegrasyonları hedef Windows makinede ayrıca doğrulanmalıdır.

## Phlox V6.1 paketleme

- Pencere başlığı: `Phlox Visual Studio // V6.0`; pencere ikonu build sırasında `assets/generate_icon.py` tarafından `assets/phlox_icon.ico` olarak üretilir.
- TAB menüsünde Phlox Studio markası, temiz kayıt, süre, kalite, FPS, görsel sığdırma, ses kaynağı ve filigran seçenekleri bulunur. Seçimler `settings.json` içinde kalıcıdır.
- `run_engine.py`, `--windowed` derlemede `stdout`/`stderr` None olduğunda güvenli akış nesnesi kullanır.
- `core/ffmpeg_utils.py`, `imageio_ffmpeg.get_ffmpeg_exe()` yolunu önceliklendirir.
- `KUR_VE_EXE_YAP.bat`, tanımlı Python 3.12 yolunu, ardından `py -3.12` veya `python` komutunu dener.

## Kabul testi sınırları

CI; CPU SDF, sahne çizimi, fallback, modül sözleşmeleri ve headless davranışı doğrular. Gerçek Windows loopback cihazı, Spotify/WinRT metadata, OpenGL sürücüsü, FFmpeg codec/encoder ve hedef laptopta gerçek zamanlı FPS ayrıca fiziksel cihazda doğrulanmalıdır. Donanım entegrasyonlarının bulunması tek başına 60 FPS garantisi değildir.
