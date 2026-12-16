# Windows Pilot v0.0.7 — yerel test
Yalnızca geliştirici testi. İmzasız taşınabilir uygulama; şirket BT politikasına uygunluk ve kullanıcı onayı gerekir. Güvenlik uyarılarını atlamayın. Yönetici izni, firewall kuralı, otomatik başlangıç veya harici bağlantı gerekmez.

1. GitHub Actions çıktısının SHA256 değerini kontrol edin, ZIP'i ayrı bir klasöre açın.
2. Blender 4.5 LTS içinde fabrika varsayılan sahnesiyle başlayın; şirket CAD dosyalarını açmayın.
3. Edit > Preferences > Add-ons menüsünde Install from Disk ile BlenderConnector_Addon_v0.0.7.zip dosyasını seçin, etkinleştirin.
4. 3D Viewport N paneli > Connector > Start read-only bridge > Copy local pairing details.
5. BlenderConnector klasöründeki BlenderConnector.exe dosyasını normal kullanıcı olarak açın, Pair from clipboard, Read scene. Yerel sağlık servisi ayrı bir teşhis bileşenidir, eşleştirme için açılması gerekmez.
6. Varsayılan sahne üç objeyi içermelidir (Cube, Camera, Light); tabloyu Blender Outliner ile karşılaştırın. Stop bridge sonrası Read scene başarısız olmalı.
7. ChatGPT bağlantısı bu sürümde yoktur. Ekran görüntüsü paylaşırken yalnız sentetik sahne, token/clipboard içeriği yok.
8. Kaldırma: masaüstünü kapatın, Blender bridge'i durdurun, add-on'u devre dışı bırakıp kaldırın, açılan pilot klasörünü silin.

Geliştirici kabulü: gerçek kullanıcı ortamı ve güvenlik onayı olmadan dağıtıma hazır değil.
