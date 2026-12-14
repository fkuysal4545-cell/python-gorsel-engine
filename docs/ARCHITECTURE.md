# Motor Mimarisi

## Katmanlar

1. Scene Manager: sahne seçimi, yaşam döngüsü ve geçişler.
2. Entity System: update(dt) ve draw(surface) arayüzlü nesneler.
3. Layer System: arka plan, atmosfer, ana nesneler, ön plan ve HUD derinlik sırası.
4. Renderer: 2D, perspektif 3D, ASCII, SDF/ray marching.
5. Post-Processing: bloom, dithering, VHS/RGB separation, CRT ve vignette.
6. Output Pipeline: Pygame ekranı, PNG kareleri ve MP4 dışa aktarımı.

## Ana döngü

Önerilen zaman adımı:

```python
dt = min(clock.tick(FPS) / 1000.0, 0.05)
```

Sabit zaman adımı gereken fizik simülasyonlarında accumulator/fixed timestep tercih edilir.

## Thread güvenliği

- Pygame Surface oluşturma, çizim ve ekran sunumu ana thread'de kalır.
- Ses yakalama/FFT ve Windows medya metadata sorguları daemon worker thread'lerde çalışabilir.
- Worker sonuçları thread-safe kuyruk veya kontrollü paylaşılan durum üzerinden aktarılır.
- Ses veya medya servisi kullanılamazsa sahne çalışmaya devam eder.

## 3D dönüş ve izdüşüm

X/Y/Z dönüşleri saf matematik veya NumPy matrisleriyle uygulanır. Perspektif izdüşümde:

```python
factor = fov / z_depth
screen_x = center_x + x * factor
screen_y = center_y - y * factor
```

Yakın düzlemin arkasındaki poligonlar Sutherland-Hodgman ile kırpılır. Kesişim:

```python
t = (near - z1) / (z2 - z1)
intersection = p1 + t * (p2 - p1)
```

Painter sıralaması kamera derinliğine göre uzaktan yakına yapılır. Gerçek piksel derinliği gereken sahnelerde z-buffer kullanılır.

## Performans

- Fontları ve glyph atlaslarını bir kez üret.
- Statik arka planları mümkünse bir kez çiz.
- Parçacıklar için object pool kullan.
- Büyük görüntüleri gereksiz yere her kare kopyalama.
- Profil almadan optimizasyon varsayımı yapma.
