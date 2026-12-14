# Python Görsel Engine

Python 3.12 ve Pygame tabanlı yaratıcı kodlama ve gerçek zamanlı görsel üretim projesi.

## Amaç

Tekrar kullanılabilir bir görsel motoru geliştirmek: prosedürel sahneler, 2D/3D çizim, ASCII render, parçacıklar, ses tepkili efektler ve sinematik post-processing.

## Ortam

- Windows 11
- Python 3.12 64-bit
- Pygame 2.6.1
- NumPy, Pillow
- İhtiyaca göre OpenCV, FFmpeg, soundcard ve moderngl

## Mimari

- `engine/`: ana döngü, sahne yönetimi, olaylar ve zaman adımı
- `renderers/`: 2D, 3D, ASCII ve SDF render sistemleri
- `effects/`: CRT, VHS, bloom, dithering, sis ve parçacıklar
- `scenes/`: bağımsız görsel sahneler
- `audio/`: loopback yakalama ve FFT analiz
- `integrations/`: Windows medya oturumu gibi entegrasyonlar
- `examples/`: çalıştırılabilir örnekler
- `docs/`: teknik kararlar ve proje hafızası
- `tests/`: matematik ve yardımcı sistem testleri

## Geliştirme ilkeleri

- Kaynak dosyaları tam ve doğrudan çalıştırılabilir tut.
- Render işlemlerini ana Pygame thread'inde yürüt.
- Ses ve medya sorgularını gerektiğinde daemon worker thread'lere taşı.
- Dinamik nesnelerde delta time kullan ve dt değerini sınırla.
- Font, glyph atlası ve sabit yüzeyleri render döngüsü dışında önbelleğe al.
- Kamera yakın düzlemi kırpmasını gerçek kesişim noktalarıyla yap.
- Post-processing sırasını açıkça tanımla.
- Donanım hızlandırma yoksa güvenli CPU fallback sun.

## Durum

Bu depo başlangıç dokümantasyonunu içerir. Önceki sohbetlerde geliştirilmiş sahnelerin kaynak kodları, tam dosyaları doğrulanıp eklendikçe sürümlenecektir.
