# macOS Pilot — v0.0.7
Apple Silicon (arm64) ve Intel (x86_64) ayrı paketlerdir. Apple menüsü > Bu Mac Hakkında ile işlemciyi kontrol edin. Uygulama çalışma ortamını içerir; ek Python veya Homebrew kurulumu hedeflenmez. Yalnızca özel geliştirici pilotu; ad-hoc imza, Apple Developer ID/notarizasyon yok. Gatekeeper/kurumsal güvenlik uyarıları varsa çalıştırmayın, güvenlik ayarlarını atlamayın; durumu bildirin. Nihai dağıtım için imza/notarizasyon gerekir.

1. Kendi mimarinize ait arşivi ve SHA256 dosyasını alın; Terminal'de indirme dizininden shasum -a 256 -c <dosya>.sha256 ile doğrulayın.
2. Arşivi açın. BlenderConnector.app yerel uygulamadır. Blender 4.5 LTS varsayılan sahnesini açın, şirket CAD dosyası kullanmayın.
3. Blender Preferences > Add-ons > Install from Disk ile BlenderConnector_Addon_v0.0.7.zip yükleyin ve etkinleştirin.
4. 3D Viewport N paneli > Connector > Start read-only bridge > Copy local pairing details.
5. BlenderConnector.app > Pair from clipboard > Read scene. Cube, Camera, Light görünmeli. Stop bridge sonrası yeni sahne okuma başarısız olmalı.
6. Probe ayrı pakettir; ChatGPT MCP gerçek çağrı henüz doğrulanmadı. Token/clipboard içeriğini sohbetle paylaşmayın. Probe'u yalnız desteklenen yerel eklenti yükleme yolu doğrulandıktan sonra test edin.
7. Kaldırma: bridge'i durdur, masaüstü uygulamasını kapat, add-on'u kaldır ve pilot klasörünü sil. Hiçbir otomatik başlatma veya harici ağ bağlantısı yok.

macOS GUI ve izin davranışı gerçek kullanıcı testi gerektirir. Intel veya arm64 derleme başarılı olsa bile diğer mimari otomatik olarak doğrulanmış sayılmaz.
