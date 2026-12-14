# V14.0 Clean Studio

Sade Python/BAT başlatıcısı ve Windows masaüstü yakalama tabanlı MP4 üreticisi.

## Kurulum

Python 3.12 önerilir.

    python -m pip install -r requirements.txt
    python run_engine.py

## Gerçek süreçte çalıştırma

Bir .py veya .bat dosyasını pencereye sürükleyin ya da O/DOSYA seçicisini kullanın. .py dosyası gerçek python.exe ile, .bat dosyası cmd.exe /d /c ile başlatılır. Her ikisi de kendi dosya klasörünü çalışma dizini olarak kullanır ve bağımsız Windows konsolunda/penceresinde çalışır. Pygame sanal ekranı, monkeypatch, sahne kodu enjeksiyonu veya kare aktarımı kullanılmaz. Sahnenin set_mode, convert, mixer, pencere boyutu ve olay döngüsü kendi sürecinde çalışır. Stüdyo kapatıldığında başlatılan süreç sonlandırılır. EXE sürümünde sahne başlatmak için sistemde PATH üzerinden bulunabilen gerçek python.exe gerekir.

## Görsel bağlama

JPG, JPEG, PNG veya WEBP dosyasını .py/.bat dosyasından önce veya sonra bırakabilirsiniz. Başlatılan sürece PHLOX_IMAGE_PATH ortam değişkeni aktarılır. Kaynak dosyada sabit metin olarak bulunan eksik .jpg/.jpeg/.png/.webp dosya referansları hedef klasörde yoksa, seçilen fotoğraf ilgili göreli dosya adıyla geçici kopyalanır. Var olan dosyaların üzerine yazılmaz; mutlak yollar ve klasör dışına çıkan yollar kopyalanmaz. Geçici kopyalar başlatılan süreç kapandığında temizlenir. Bu işlem çalışma zamanında dinamik oluşturulan dosya adlarını veya BAT içindeki değişkenlerle kurulan yolları tespit edemez.

## Kayıt

F10 veya KAYIT düğmesi Windows masaüstünü FFmpeg gdigrab ile doğrudan yakalar; böylece ayrı Pygame penceresi ve sahne gerçek görüntüsü kayda girer. Sistem sesi SoundCard WASAPI loopback ile eşzamanlı kaydedilip MP4'e AAC olarak eklenir. Çıktılar exports/ klasörüne yazılır. ESC kayıt sırasında kaydı durdurur; tekrar ESC uygulamadan çıkar.

60 FPS hedefi FFmpeg'e istenir ve sabit kare hızlı çıktı oluşturulur. Gerçek yakalama hızı Windows masaüstü kompozitörü, ekran çözünürlüğü, GPU/CPU yükü, FFmpeg ve disk hızına bağlıdır; sıfır gecikme veya her donanımda gerçek 60 FPS garanti edilemez. gdigrab sanal masaüstünün tamamını yakalar; yalnızca seçili pencereyi izole etmez. Çoklu monitör ve DPI ölçeklendirme davranışı Windows yapılandırmasına göre değişebilir.

## Kontroller

- O / DOSYA: .py veya .bat seç
- KLASÖR: klasörden main.py, run.py, app.py, start.bat veya run.bat seç
- GÖRSEL BAĞLA: çalışan süreci bağlı fotoğrafla yeniden başlat
- F10: masaüstü kaydını başlat/durdur
- TAB: kontrol çubuğunu gizle/göster
- ESC: kaydı durdur veya uygulamadan çık

## EXE

Windows'ta KUR_VE_EXE_YAP.bat dosyasını çalıştırın. PyInstaller çıktısı dist/CleanStudio.exe olur.

Python ve BAT dosyaları çalıştırılabilir koddur. Yalnızca güvendiğiniz dosyaları açın; ayrı süreç kullanımı güvenlik sandbox'ı değildir.
