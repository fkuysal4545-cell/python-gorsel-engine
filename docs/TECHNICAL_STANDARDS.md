# Teknik Standartlar

## Bayer 4x4 dithering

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

Matris aralığı [-0.5, 0.4375]. Görüntüye tiled olarak uygulanır; sonuç 0-255 aralığına kırpılır ve piksel en yakın palet rengine Öklid uzaklığıyla eşlenir.

## Pygame -> OpenCV

Pygame surfarray boyut sırası (W,H,RGB), OpenCV kare sırası (H,W,BGR):

```python
frame = pygame.surfarray.array3d(screen)
frame = np.transpose(frame, (1, 0, 2))
frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
video_writer.write(frame)
```

Video tamamlandığında writer.release() çağrılmalıdır.

## Post-processing sırası

Sahne standardı:
1. Bayer dithering
2. VHS yatay bozulma ve RGB kanal ayrımı
3. CRT scanline/vignette

Scanline yüzeyini bir kez üretip son aşamada uygulamak tercih edilir. Gerçek RGB ayrımı için kanalları ayrı ayrı yatay kaydır; tek renkli bir multiply mask gerçek kanal ayrımı değildir.

## Atmosfer ve derinlik

Sahne gerektiğinde en az dört görsel katman kullanır:
1. Arka plan
2. Orta plan atmosferi: sis, ışık huzmeleri, yıldızlar
3. Ön plan parçacıkları
4. Post-processing: CRT, VHS, vignette ve HUD/kod paneli

## ASCII dönüşüm

- Hücre tabanlı rasterizasyon kullan.
- Glyph atlasını önceden önbelleğe al.
- Önerilen karakter kümesi: ` .:-=+*#%@`
- Statik arka planı her kare yeniden dönüştürme.
- Windows font aramasında Consolas yolu `C:\\Windows\\Fonts\\consola.ttf` kontrol edilebilir.

## Ses tepkili görseller

- soundcard loopback yakalama için include_loopback=True.
- 44100 Hz örnekleme başlangıç tercihi.
- FFT öncesi pencereleme uygula.
- Bantları yumuşat; glitch tetiklerinde hysteresis ve cooldown kullan.
- Ses işleme thread'inde Pygame çizimi yapma.

## Varsayılanlar

- 24 FPS sinematik
- 30 FPS standart
- Delta time clamp: 0.05 saniye
- Windows 11, Python 3.12 64-bit
