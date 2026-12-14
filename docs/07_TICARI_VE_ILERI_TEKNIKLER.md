# Ticari ve İleri Teknikler

Bu belge, Python Görsel Engine'in sosyal medyada paylaşılabilir, yüksek kaliteli ve tekrar kullanılabilir yaratıcı kodlama projeleri üretmesi için ileri seviye standartlarını tanımlar. Sistemler bağımsız modüller olmalı; temel Pygame motoru bu opsiyonel katmanlara zorunlu olarak bağlanmamalıdır.

## Tasarım ilkeleri

- Simülasyon, ses üretimi, çizim ve video kodlama sorumlulukları ayrılır.
- Animasyonlar delta time veya sabit zaman adımıyla ilerler; FPS'e bağlı hareket kullanılmaz.
- Harici bağımlılıklar opsiyonel tutulur. Özellik kullanılamadığında temel sahne çalışmaya devam eder.
- Rastgelelik için seed desteği sağlanır; aynı sahne tekrar üretilebilir.
- Sosyal medya kompozisyonu, güvenli alanlar, okunabilirlik ve döngü sürekliliği en başta planlanır.
- Her modül için küçük doğrulama sahnesi veya test bulunur.

---

## 1. Generative Music ve Satisfying Physics Loop

### Hedef

Çember, çokgen veya başka kapalı sınırlar içinde hareket eden parçacıkların çarpışmalarını görsel ve işitsel olaylara dönüştürmek. Her çarpışma nota, ışık darbesi, halka, parçacık patlaması veya fizik parametresi değişimi üretebilir.

### Fizik simülasyonu

- Parçacık konumu ve hızı kayan nokta hassasiyetinde tutulur.
- Çarpışma hesabı çizim kodundan ayrı bir fizik güncellemesinde yapılır.
- Dairesel sınır için parçacığın merkezden uzaklığı, kullanılabilir iç yarıçapla karşılaştırılır.
- Çarpışma normali merkezden parçacığa doğru normalize edilir.
- İdeal elastik yansıma: v_new = v - 2 * dot(v, n) * n.
- Çokgen sınırda her kenar için en yakın nokta/mesafe veya swept collision yaklaşımı kullanılır. Yalnızca son konumu kontrol etmek, yüksek hızlarda sınırın içinden geçmeye neden olabilir.
- Hız artışı, yarıçap büyümesi veya halka kırılması gibi kurallar çarpışma olayında uygulanır. Değerler üst sınırlarla korunur; sıfır uzunluklu normal ve kontrolsüz enerji artışı engellenir.
- Aynı fizik adımında yinelenen çarpışmaları önlemek için temas çözümlemesi ve temas durumu/cooldown kullanılır.
- Kararlı simülasyon için accumulator tabanlı fixed timestep önerilir. Başlangıç fizik adımı 1/120 saniye olabilir; çizim 30 veya 60 FPS çalışabilir.

### Çarpışma olay sözleşmesi

Fizik sistemi çizim ve ses modüllerini doğrudan çağırmak yerine olay üretmelidir. Önerilen alanlar:

- position: çarpışma noktası
- normal: yüzey normali
- speed: çarpışma öncesi normal hız bileşeninin büyüklüğü
- energy: görsel/ses şiddeti için normalize edilmiş enerji
- entity_id: çarpışan nesne kimliği
- timestamp veya simulation_step: olay zamanı

Sahne bu olayı dinleyerek halka, kıvılcım, kamera tepkisi, nota ve HUD güncellemesi oluşturur. Böylece fizik sistemi ses veya görsel efekt ayrıntılarına bağımlı olmaz.

### SynthEngine: prosedürel ses

Harici MP3/WAV gerektirmeyen sentezleyici NumPy ile örnek dizileri üretir ve Pygame mixer üzerinden çalar.

- Mixer, ilk ses oluşturulmadan önce açıkça yapılandırılır. Başlangıç profili 44100 Hz, signed 16-bit ve stereo olabilir; gerçek ayar platformda doğrulanmalıdır.
- Nota frekansı MIDI eşit aralıklı akort formülüyle hesaplanır: f = 440 * 2 ** ((midi_note - 69) / 12).
- Pentatonik veya minör gam, MIDI nota listesi ya da interval dizisi olarak tanımlanır. Her çarpışmada sıradaki nota veya enerjiye göre seçilen nota çalınır.
- Dalga biçimleri sinüs ve üçgen olabilir. Üçgen dalga harmonik toplamla üretilecekse harmonik sayısı sınırlandırılır; yüksek frekanslarda aliasing azaltılmalıdır.
- Nota örneğine kısa attack/decay/release zarfı uygulanır. Ani genlik kesilmesi klik sesi oluşturabilir.
- Çıkış genliği normalize edilir ve clipping önlenir. Stereo çıkışta kontrollü pan kullanılabilir.
- Aynı notanın çok sık tetiklenmesini sınırlamak için minimum tetik aralığı veya ses kanalı havuzu kullanılır.

### Ses performansı ve thread güvenliği

- Her çarpışmada yeni ses nesnesi üretmek yerine nota örneklerini önceden hazırlayıp cache'lemek tercih edilir.
- pygame.sndarray.make_sound için NumPy dizisinin mixer'ın beklediği şekil, dtype ve kanal düzeninde olduğundan emin olunmalıdır.
- Ses örneği hazırlığı pahalıysa önceden veya worker thread'de yapılabilir; Pygame Surface çizimi worker thread'e taşınmaz.
- Gerçek zamanlı ses callback'i gibi davranan ağır Python döngüleri kullanılmaz. Mixer kanal sistemi ve önceden hazırlanmış kısa örnekler tercih edilir.
- Ses aygıtı açılamazsa sahne sessiz görsel modda çalışmayı sürdürür.
- SynthEngine; play_note, next_scale_note, set_master_volume, mute ve shutdown gibi açık bir arayüz sunabilir.

### Görsel çarpışma dili

Her çarpışma tek bir görsel olay olarak ele alınır:

1. Çarpışma noktasında parlak çekirdek flaşı.
2. Dışa doğru genişleyen neon halka veya eşmerkezli halkalar.
3. Çarpışma normaline göre yayılan kıvılcım parçacıkları.
4. Nota frekansı veya enerjiyle ilişkilendirilmiş renk/parlaklık.
5. Enerjiye bağlı kısa kamera veya kompozisyon tepkisi.

Halka nesneleri object pool ile yönetilir. Yaşam süresince yarıçap ve alfa yumuşakça değişir. Ömrü biten veya ekran dışına taşan nesneler havuza döner.

---

## 2. Dikey sosyal medya formatı ve FFmpeg render pipeline

### Hedef

Sahneleri Reels, TikTok ve Shorts için 9:16 dikey kompozisyonda; Pygame penceresi göstererek gerçek zamanlı veya pencere göstermeden çevrimdışı render ederek MP4'e aktarabilmek.

### Çözünürlük ve zaman standardı

- Varsayılan dikey çıktı 1080x1920, 9:16.
- Varsayılan yüksek akıcılık 60 FPS.
- İsteğe bağlı 720x1280 önizleme profili.
- Render süresi ve çıktı süresi birbirinden ayrılır. Offline render'da simülasyon zamanı her kare için deterministik ilerletilir.
- Sosyal medya metinleri ve ana nesneler kenarlardan uzak güvenli alanlarda tutulur.
- İlk ve son kare arasında süreklilik isteniyorsa animasyon periyodik parametrelerle tasarlanır; son kareyi ilk kareye kopyalamak tek başına seamless loop sağlamaz.

### VideoExporter modülü

Önerilen sorumluluklar:

- VideoExporter: FFmpeg sürecini başlatır, kareleri pipe'a yazar ve süreci güvenli kapatır.
- RenderConfig: genişlik, yükseklik, FPS, codec, bitrate/CRF, preset, pixel format ve çıktı yolu.
- FrameSource: Pygame Surface veya NumPy RGB karelerini sağlar.
- OfflineRenderer: pencere göstermeden sahne güncellemelerini ve çizimini yürütür.
- PreviewRenderer: istenirse aynı sahneyi Pygame penceresinde gösterir.

### FFmpeg rawvideo pipe standardı

FFmpeg kurulu ve PATH üzerinden erişilebilir olmalı; başlangıçta ffmpeg -version kontrol edilir. Süreç subprocess.Popen ile argüman listesi kullanılarak başlatılır; shell=True kullanılmaz.

Önerilen rawvideo girdi parametreleri:

- -f rawvideo
- -pix_fmt rgb24
- -s:v 1080x1920
- -r 60
- -i -

H.264 MP4 için tipik çıktı seçenekleri -c:v libx264, -pix_fmt yuv420p, -movflags +faststart ve ihtiyaca göre -preset ile -crf veya -b:v ayarlarıdır. Yüksek bit hızlı 1080x1920/60 FPS içerikte başlangıç bitrate aralığı sahne karmaşıklığına göre yaklaşık 20-35 Mbit/s denenebilir; kalite ve dosya boyutu gerçek çıktı üzerinde kontrol edilir. CRF ve sabit bitrate farklı kalite hedefleridir; gereksinime göre biri seçilir.

### Kare aktarımı

Pygame surfarray.array3d çıktısı (W, H, RGB) sırasındadır. FFmpeg rgb24 rawvideo girdisi (H, W, RGB) düzeninde ardışık bayt bekler. Kare eksenleri çevrilmeli ve sürekli bellek düzenine alınmalıdır:

~~~python
frame = pygame.surfarray.array3d(surface)
frame = np.transpose(frame, (1, 0, 2))
frame = np.ascontiguousarray(frame, dtype=np.uint8)
process.stdin.write(frame.tobytes())
~~~

- Kare boyutu yapılandırmadaki genişlik/yükseklikle eşleşmelidir.
- Rawvideo pipe'a ses veya başlık verisi karıştırılmaz.
- Pipe yazımı bloklayabilir; offline render'da bu normaldir. Gerçek zamanlı yakalamada kuyruk büyümesi ve kare düşürme politikası tanımlanmalıdır.
- stderr=PIPE kullanılıyorsa FFmpeg hata çıktısı eşzamanlı okunmalı veya dosyaya yönlendirilmelidir; dolan stderr pipe süreci kilitleyebilir.
- Kapanışta stdin kapatılır, süreç beklenir ve dönüş kodu kontrol edilir. Hata durumunda geçici dosya/çıktı temizliği yapılır.
- İsteğe bağlı ses mux işlemi ayrı aşamada yapılır. Video pipe'a PCM ses verisi gelişigüzel eklenmez.

### Pencere ve headless çalışma

- Headless mod, Pygame'in desteklediği uygun video driver ile veya ekransız Surface tabanlı render yolu ile tasarlanır. pygame.display.set_mode gereksinimi kullanılan modüllere göre doğrulanmalıdır.
- Preview modu ile offline modu aynı sahne API'sini paylaşır.
- Kullanıcıya ilerleme, iptal ve FFmpeg hata durumu gösterilebilir.
- 60 FPS çıktı üretmek, simülasyonun 60 FPS gerçek zamanlı çalışmasını gerektirmez; offline render her kareyi sırayla hesaplayabilir.

---

## 3. GPU hızlandırmalı shader altyapısı: opsiyonel ModernGL katmanı

### Hedef

Ağır fraktallar, raymarching 3D sahneler, gerçek CRT lens eğriliği, bloom ve geniş ölçekli piksel işlemlerini GPU üzerinde çalıştırabilmek.

### Mimari

- Pygame pencere, olay ve sahne yaşam döngüsünü yönetir.
- ModernGL, OpenGL context üzerinde shader ve GPU kaynaklarını yönetir.
- CPU tarafındaki sahne parametreleri uniform olarak GPU'ya aktarılır.
- GPU çıktısı texture/framebuffer üzerinden Pygame ile paylaşılır veya okunarak video exporter'a aktarılır.
- ModernGL temel motor için zorunlu değildir. Import veya context oluşturma başarısız olursa CPU/Pygame fallback çalışır.

### Shader standartları

- Shader kaynakları ayrı .vert ve .frag dosyalarında tutulabilir; küçük deneylerde gömülü kaynak da kabul edilir.
- GLSL sürümü ve OpenGL context gereksinimi başlangıçta kontrol edilir.
- Ekran boyutu, zaman, kamera, renk paleti ve efekt yoğunluğu uniform olarak iletilir.
- Raymarching'de maksimum adım, maksimum mesafe, yüzey epsilon'u ve normal hesabı sınırlandırılır. Sonsuz döngü veya aşırı örnekleme yapılmaz.
- Fraktal ve raymarching iterasyon sayıları kalite profilleriyle yönetilir.
- GPU texture/framebuffer boyutları yeniden boyutlandırmada güncellenir ve eski kaynaklar serbest bırakılır.
- GPU kaynakları doğru context/thread üzerinde oluşturulur ve yok edilir.

### Gerçek CRT barrel distortion

CRT eğriliği yalnızca scanline çizmek değildir. Ekran UV koordinatları merkez etrafında normalize edilir, radial warp uygulanır ve sonuç kaynak texture'dan örneklenir. Kenarlarda oluşan boş alanlar maske/vignette ile kapatılır. RGB aperture mask, chromatic aberration, scanline ve bloom ayrı shader aşamaları olarak açılıp kapatılabilir.

### Performans ve uyumluluk

- Her kare GPU texture'ını CPU'ya okumak pahalıdır. Mümkün olduğunca post-processing ve kompozisyon GPU üzerinde tutulur.
- Video export gerektiğinde GPU readback maliyeti ölçülür; asenkron readback yöntemleri ancak ihtiyaç varsa eklenir.
- Shader derleme hataları kullanıcıya açıkça raporlanır ve CPU fallback sunulur.
- NVIDIA RTX 4060 Laptop GPU güçlü bir hedef olsa da sistem yalnızca bu GPU'ya özel varsayımlarla yazılmaz; OpenGL sürücüsü ve context yetenekleri çalışma anında sorgulanır.
- Pygame ve ModernGL context paylaşımı platforma ve context kurulumuna bağlıdır; aynı context'in paylaşılabildiği varsayılmaz. Entegrasyon küçük bir doğrulama prototipiyle test edilir.

---

## 4. Veri tabanlı sahne ayarları: Preset / Theme System

### Hedef

Renk paleti, arka plan, ışık, yerçekimi, hız, parçacık yoğunluğu, glitch şiddeti, dithering ve ses karakterini sahne kodunu değiştirmeden seçilebilir tema profillerinden yönetmek.

### ThemeConfig standardı

ThemeConfig bir dataclass veya doğrulanan sözlük olabilir. Önerilen alan grupları:

- name: tema kimliği
- palette: ana, ikincil, vurgu ve arka plan renkleri
- background: arka plan tipi ve atmosfer ayarları
- physics: gravity, speed multiplier, restitution ve parçacık sınırları
- post: glitch intensity, scanline opacity, bloom ve dither ayarları
- audio: scale, root note, waveform, volume ve note duration
- render: çözünürlük, FPS, glow ve kalite profili

Tema profilleri:

| Tema | Görsel karakter | Kullanım |
|---|---|---|
| Cyberpunk | Neon cyan, magenta, koyu lacivert | Teknoloji ve şehir atmosferi |
| Gothic | Kömür siyahı, kemik beyazı, koyu bordo | Dramatik ve yüksek kontrast |
| GameBoy | Sınırlı yeşil ton paleti | Retro piksel ve dithering |
| Matrix | Siyah, yeşil ve parlak yeşil | Dijital yağmur ve terminal estetiği |
| Vaporwave | Pembe, mor, pastel cyan | Retro-fütürizm |

### Kurallar

- Tema nesneleri sahne örneğine aktarılır; global mutable sözlük kullanılmaz.
- Varsayılan tema kopyalanır veya immutable veri modeli kullanılır; bir sahnenin tema değişikliği başka sahneyi etkilemez.
- Eksik alanlar güvenli varsayılanlarla tamamlanır.
- Renklerin RGB aralığı 0-255, hız/yerçekimi ve yoğunlukların aralıkları doğrulanır.
- Kullanıcı temayı başlangıç argümanı, JSON dosyası veya sahne menüsü üzerinden seçebilir.
- Tema değişiminde renkler ve parametreler istenirse kısa geçişle interpolate edilir.
- Tema dosyaları kod çalıştırmaz; JSON gibi veri formatları tercih edilir.
- schema_version alanı eklenerek eski preset'lerin yeni motorla uyumlu dönüştürülmesi sağlanır.

---

## 5. İlk referans sahne: Satisfying Geometric Music Loop

### Konsept

Koyu arka planın merkezinde ince neon çizgilerden oluşan büyük bir geometrik sınır bulunur. İçeride tek bir parlak parçacık fixed timestep ile hareket eder. Her duvar çarpışmasında bir nota çalar; temas noktasından dışarı doğru büyüyen neon halkalar ve kısa kıvılcımlar yayılır. Çarpışma enerjisi arttıkça nota seviyesi, halka parlaklığı ve parçacık izi değişir.

### Görsel katmanlar

1. Arka plan: Derin lacivert/siyah gradient, çok hafif yıldız/toz parçacıkları ve merkezden yayılan düşük yoğunluklu ışık.
2. Geometrik sınır: İnce cyan/magenta neon çember veya çokgen; çarpışma noktasında kısa süreli parlama.
3. Fizik nesnesi: Parlak çekirdek, hareket izi ve kontrollü hız artışı.
4. Çarpışma efektleri: Genişleyen halka havuzu, kıvılcımlar ve kısa ışık patlaması.
5. Post-processing: Hafif bloom, kontrollü RGB ayrımı, CRT scanline ve vignette. Efektler geometrinin okunabilirliğini boğmamalı.
6. HUD: Tema adı, çarpışma sayısı, aktif nota/gam, hız ve ses durumu.

### Ses davranışı

Başlangıçta seçilen minör veya pentatonik gamda her çarpışma bir sonraki notayı tetikler. Nota süresi ve ses seviyesi çarpışma enerjisine göre ayarlanır. Önceden hazırlanmış kısa sinüs/üçgen örnekleri kullanılır; ses devre dışıysa görsel döngü tam çalışır.

### Döngü ve paylaşım hedefi

- İlk sürüm tek parçacık ve dairesel sınırla başlar; sonra çokgen sınır, çoklu parçacık ve halka kırılma varyantları eklenir.
- Döngü süresi ve çarpışma dizisi deterministik seed ile tekrar üretilebilir.
- Gerçek seamless loop için simülasyon durumu başlangıç durumuna dönmeli veya döngü baştan deterministik render edilmelidir.
- Dikey 1080x1920 ve 60 FPS ana çıktı profili; daha düşük çözünürlük önizleme profili olabilir.
- Video, müzik ve görsel efektler aynı simülasyon olaylarından türetilir; böylece ses-görüntü senkronu korunur.

### İlk geliştirme sırası

1. Fixed timestep ile dairesel sınır ve tek parçacık çarpışması.
2. Çarpışma olay sözleşmesi ve halka/particle pool.
3. SynthEngine ve önceden cache'lenmiş pentatonik nota örnekleri.
4. Cyberpunk/Gothic/GameBoy/Matrix/Vaporwave ThemeConfig profilleri.
5. Pencere önizlemesi ve FFmpeg offline export.
6. İsteğe bağlı ModernGL bloom/CRT shader katmanı.

---

## 6. Kabul ve doğrulama kontrol listesi

- [ ] Fizik simülasyonu çizimden ayrıdır ve fixed timestep kullanır.
- [ ] Çarpışmalar yüksek hızlarda sınırdan geçmez; normal ve yansıma hesabı test edilmiştir.
- [ ] Ses notaları önceden hazırlanır veya kontrollü cache kullanır; ses yokken sahne çökmemektedir.
- [ ] Tema değerleri doğrulanır ve global durum sızıntısı yoktur.
- [ ] Video kare boyutu, FPS, renk kanalı sırası ve piksel formatı doğrulanmıştır.
- [ ] FFmpeg süreç kapanışı ve hata kodu kontrol edilir.
- [ ] GPU katmanı opsiyoneldir; shader/context hatasında fallback çalışır.
- [ ] 9:16 kompozisyon güvenli alanları gözetir.
- [ ] Döngü hedefleniyorsa ilk/son kare ve simülasyon durumu karşılaştırılır.
- [ ] Performans ölçülür; pahalı işlemler render döngüsünde gereksiz yere tekrarlanmaz.

Bu belge ileri seviye yaratıcı kodlama modüllerinin mimari standardıdır; her sahnede bütün özelliklerin aynı anda açılması gerekmez.
