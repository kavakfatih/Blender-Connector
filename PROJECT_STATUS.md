# Proje durumu
- 2026-12-16 — Windows öncelikli; macOS Windows onayı sonrası. Windows pilot v0.0.7 korunuyor; MCP kaynak v0.0.8; main v0.0.1.
- Windows/Linux 54/54 CI başarılı; Windows kullanıcı yerel Blender bağlantısı doğrulandı.
- BC-TEST-005: bağımsız Windows Probe v0.0.3 EXE ve stdio testi başarılı. Artifact indirildi, SHA256 ve PE x64 doğrulandı. Plugin ilk yüklemesinde portable command formatı reddedildi; ./server/BlenderConnectorProbe.exe düzeltmesi ile yeni PRIVATE plugin başarıyla oluşturuldu. Gerçek ChatGPT çağrısı bekliyor.
- Yeni plugin ID plugins_6b22e0a457788191ae185b01fedbf6a7. Önceki Probe korunuyor. Yeniden derleme CI bekliyor; binary değişmedi.
- KULLANICI KONTROLÜ GEREKLİ: Windows Probe kurulumu ve BC-TEST-005 gerçek araç çağrısı. Python gerekmez; güvenlik uyarısı varsa dur. Blender sahnesi/anahtar paylaşımı yok.
- macOS dalı phase-05-macos-pilot korunuyor; iki derleme başarısız, teşhis Windows kabulü sonrasına ertelendi.
- Aktif dal phase-05-windows-probe. ONAY 01–03 bekliyor. Kanıt: 07_Reports/BC-TEST-005.md.

- BC-TEST-005 kullanıcı sonucu NOT EXECUTED; gerçek araç yok. Bağımsız izin sorgusu not_installed, araç keşfi []. Yeni kişisel eklenti oluşturulmayacak. BC-TEST-006 yerel kaynak ve gerçek Windows EXE teşhisi için ayrı test ZIP'i hazırlandı. Kullanıcı kontrolü gerekli; yerel Work desteği doğrulanmazsa tekrarlı kurulum durdurulacak. Rapor: 07_Reports/BC-TEST-005_RESULT.md.
