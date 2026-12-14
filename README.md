# Python Görsel Engine V5.0 Ultimate

Modüler Python/Pygame creative-coding motoru: deterministik prosedürel görseller, sinyal yönlendirme, spatial hashing, SDF matematiği, organik simülasyonlar ve isteğe bağlı GPU/video altyapısı.

## Kurulum

Windows 11 ve Python 3.12 önerilir.

```powershell
py -3.12 -m pip install -r requirements.txt
python -m scenes.master_showcase
```

Konsolsuz başlatmak için `baslat.bat` dosyasına çift tıkla. Bu dosya Python 3.12'nin standart Windows kurulum yolunu kullanır.

## Mimari

```text
scenes/master_showcase.py
 ├─ core/modulator.py       LFO ve sinyal yönlendirme
 ├─ core/spatial_grid.py    Spatial hash yakınlık araması
 ├─ core/themes.py          Canlı paletler
 ├─ core/exporter.py        FFmpeg / OpenCV MP4 hattı
 ├─ core/media_loader.py    JPG / PNG / GIF
 ├─ audio/onset.py          Adaptive spectral flux
 ├─ audio/synth.py          NumPy ses sentezi
 ├─ audio/media_hud.py      Windows medya oturumu
 └─ effects/                SDF, organik matematik, GLSL, film optiği
```

## Kısayollar

| Tuş | İşlev |
|---|---|
| F5 | Yeni deterministik seed |
| F9 | Ping-pong feedback |
| F12 | MP4 kaydını başlat / bitir |
| T | Tema değiştir |
| D | Bayer dithering |
| G | Glitch |
| V | VHS |
| SPACE | Timeline duraklat / devam |
| ESC | Çıkış |

## Headless test

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
python -m pytest -q
```

GitHub Actions aynı testleri Python 3.12 üzerinde çalıştırır.

## Sınırlar ve opsiyonel yetenekler

- Spatial hash normal dağılımlarda aday çiftleri azaltır; tek hücrede aşırı yoğunluk en kötü durumda O(N²) davranabilir.
- Spectral flux sınıfı PCM bloklarını analiz eder. Gerçek loopback capture bu modüle otomatik bağlanmış değildir.
- Windows medya HUD, async WinRT yenileme metodu sağlar; uygulama bir asyncio döngüsünden çağırmalıdır.
- ModernGL GLSL kaynağı ve context probe içerir. GPU context yoksa CPU yolu devam eder; bu sürüm shader'ı otomatik olarak ana sahnenin render pipeline'ına bağlamaz.
- MP4 hattı sessiz video üretir. FFmpeg varsa H.264, yoksa OpenCV MP4 kullanılır. Ses mux senkronizasyonu henüz uygulanmamıştır.
- Film optiği fonksiyonları CPU tabanlıdır. MediaLoader dosya yükleme/animasyon çözümleme sağlar; efekt zincirini otomatik giydirmez.
- Ana showcase, modülleri bir araya getiren CPU vitrindir. Tam SDF raymarch metaball görüntüleyicisi ve gerçek 3D mesh çekirdeği sonraki entegrasyon aşamasıdır.
- Gerçek Windows ses, Spotify, GPU, MP4 ve hedef donanım performansı için ayrıca cihaz kabul testi gerekir. Headless CI bunları doğrulamaz.

## Lisans

Depodaki lisans koşullarına tabidir.
