# Python Görsel Engine

Python 3.12 ve Pygame tabanlı yaratıcı kodlama, gerçek zamanlı görsel üretim ve etkileşimli sahne motoru.

**Ana depo:** https://github.com/fkuysal4545-cell/python-gorsel-engine

## Proje hedefi

Tekrar kullanılabilir bir görsel motoru kurmak: prosedürel sahneler, 2D/3D çizim, ASCII render, SDF/ray marching, parçacıklar, ses tepkili görseller ve sinematik post-processing.

## Çalışma ortamı

- Windows 11
- Python 3.12 64-bit
- Pygame 2.6.1
- NumPy ve Pillow
- İhtiyaca göre OpenCV, FFmpeg, soundcard ve moderngl

## Mimari

| Katman | Sorumluluk |
|---|---|
| Scene Manager | Sahne seçimi, yaşam döngüsü ve geçişler |
| Entity System | update(dt) / draw(surface) nesne arayüzü |
| Layer System | Arka plan, atmosfer, ana nesne, ön plan ve HUD sırası |
| Renderer | 2D, perspektif 3D, ASCII ve SDF |
| Post-Processing | Bloom, dithering, VHS/RGB separation, CRT ve vignette |
| Output Pipeline | Pygame, PNG kareleri ve MP4 dışa aktarımı |

## Kaynak dizin düzeni

```text
engine/
renderers/
effects/
scenes/
audio/
integrations/
examples/
docs/
tests/
README.md
requirements.txt
```

## Kesin geliştirme kuralları

### Kaynak ve teslim
- Her teslim tam, tek başına çalıştırılabilir dosya olmalı; kullanıcı özellikle istemedikçe eksik snippet verilmemeli.
- Kaynak kodunda açıklama satırı (#) kullanılmaması tercih edilir.
- Gerçek kaynak dosyası görülmeden eski sürümün kodu yeniden oluşturulmuş gibi sunulmaz.
- Büyük değişikliklerden önce mevcut çalışan sürüm korunur; sürüm ve commit mesajı açık yazılır.
- Test edilmemiş kod test edildi diye tanımlanmaz.

### Update / Draw ayrımı
- `update(dt)` zamanla değişen tüm durumu günceller: hareket, dönüş, parçacık fiziği, kod kaydırması, zamanlayıcılar ve rastgele efekt parametreleri.
- `draw(surface)` yalnızca mevcut durumu çizer; zaman ilerletmez, rastgele efekt durumu üretmez ve animasyon sayaçlarını azaltmaz.
- Delta time: `dt = min(clock.tick(FPS) / 1000.0, 0.05)`.
- Fizik kararlılığı gerektiğinde fixed timestep/accumulator kullanılır.

### Thread güvenliği
- Pygame Surface işlemleri, çizim ve ekran sunumu ana thread'de kalır.
- Ses yakalama/FFT ve Windows medya sorguları daemon worker thread'lerde çalışabilir.
- Worker sonuçları kuyruk veya kontrollü paylaşılan durumla aktarılır.
- Ses/medya erişimi başarısızsa görsel sahne çalışmaya devam eder.

### 3D geometri ve kamera
- X/Y/Z dönüşleri saf matematik veya NumPy matrisleriyle yapılır.
- Perspektif: `factor = fov / z_depth`.
- Near-plane clipping zorunludur. Poligonlar Sutherland-Hodgman ile kesişim noktaları interpolasyonuyla kırpılır; arkadaki köşeyi yalnızca atmak yeterli değildir.
- Painter sıralaması uzaktan yakına yapılır; gerçek piksel derinliği gereken yerde z-buffer kullanılır.
- Mouse drag input sahne açısını `update(dt)` içinde etkiler.

### Görsel katmanlar
Sahneler ihtiyaca göre en az dört derinlik katmanı kurar:
1. Prosedürel arka plan
2. Sis, ışık huzmeleri ve atmosfer
3. Ön plan parçacıkları
4. CRT/VHS, vignette ve HUD/kod paneli

### Post-processing sırası
Standart sıra:
1. Bayer dithering
2. VHS yatay bozulma ve gerçek RGB kanal ayrışması
3. CRT scanline/vignette

RGB ayrışmasında kırmızı ve mavi kanallar zıt yatay yönlerde kaydırılır; yeşil referans kalabilir. Sabit scanline yüzeyleri render döngüsü dışında hazırlanır.

### Dithering
Doğru 4x4 Bayer matrisi:

```python
BAYER_4X4 = (
    np.array([
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5]
    ], dtype=np.float32) / 16.0
) - 0.5
```

Aralık [-0.5, 0.4375]. Matris görüntü boyunca döşenir; parlaklık 0–255 aralığına kırpılır ve piksel en yakın palet rengine Öklid uzaklığıyla eşlenir.

### Pygame / OpenCV
Pygame surfarray (W,H,RGB) verir. OpenCV için (H,W,BGR) gerekir:

```python
frame = pygame.surfarray.array3d(screen)
frame = np.transpose(frame, (1, 0, 2))
frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
video_writer.write(frame)
```

Video writer sonunda `release()` çağrılır; codec ve çıkış hataları denetlenir.

### ASCII render
- Glyph atlası ve fontlar önceden önbelleğe alınır.
- Önerilen karakter seti: ` .:-=+*#%@`.
- Statik arka plan her kare yeniden ASCII'ye dönüştürülmez.
- Windows Consolas yolu: `C:\\Windows\\Fonts\\consola.ttf`.

### Ses ve medya
- soundcard loopback için `include_loopback=True`.
- Başlangıç örnekleme tercihi 44100 Hz; FFT öncesi windowing, bant smoothing ve glitch için hysteresis/cooldown.
- Windows medya oturumu WinRT API/paket isimleri kurulu ortamda doğrulanır.

## Bilinen proje sahneleri

Önceki sohbetlerde ele alınan çalışmalar: `catlights.py`, `heart_ascii.py`, `newyear.py`, `rose_ascii.py`, `kitten_ascii.py` ve Cyberpunk Pyramid (`engine.py` + `sahne_piramit.py`). Bu isimlerin listelenmesi kaynak dosyalarının bu depoda bulunduğu anlamına gelmez; yalnızca gerçekten alınan ve doğrulanan dosyalar commit edilir.

## Hedef geliştirmeler

- Modüler Scene Manager ve Entity System
- 3D wireframe, kamera ve z-buffer
- SDF/ray marching ve parametrik geometri
- ASCII renderer ve yüksek çözünürlüklü renkli ASCII
- Parçacık havuzu, flow field ve Perlin/Simplex noise
- Bloom, AO, soft shadow ve shader tabanlı CRT/VHS
- 20 bant FFT ses reaktivitesi ve medya HUD
- PNG/MP4 export hattı
