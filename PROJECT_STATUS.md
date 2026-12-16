# Proje durumu

16 Aralık 2026 · Windows x64 öncelikli · FAZ 05 açık · ONAY 01–03 bekliyor.

- Geliştirme dalı `phase-05-mcp-diagnostics`, taban `phase-05-windows-probe` / `b379c1a`. Desktop ve eklenti v0.0.7, MCP v0.0.8 geliştirme sürümü, bağımsız Windows Probe v0.0.3. Ana dal ve macOS pilotu değiştirilmedi.
- [BC-TEST-003](07_Reports/BC-TEST-003.md) kullanıcı kaydı Windows yerel eşleştirme ve üç nesne okumasını doğruluyor. [BC-TEST-006](07_Reports/BC-TEST-006_RESULT.md) hedef Windows EXE için başarılı PowerShell sonucu içeriyor.
- [FAZ 05 teknik raporu](07_Reports/PHASE_05_MCP_DIAGNOSTICS.md) 60 test, MCP SDK, sentetik başsız Blender 4.5.18 LTS, Windows paketleme ve araç keşfi kanıtlarını ayırıyor. Geçersiz istek kimliğinin adaptörü kapatması düzeltildi.
- Windows x64 CI üzerinde Codex 0.178.0 yerel katalogdan bağımsız EXE’yi başlattı, tek aracı buldu ve gerçek connector_ping çağrısını doğruladı. Codex yalnızca test aracıdır.
- Engeller halen gerçek ChatGPT araç keşfi, hedef oturumda yerel yürütme ve kullanıcı onaylı eşleştirme aktarımı. [BC-TEST-004](07_Reports/BC-TEST-004.md) ve [005](07_Reports/BC-TEST-005_RESULT.md) ile gözlenen UI ve yetki durumu farkı açıklanmadı. Paket kaydı çalıştırma kanıtı sağlamıyor.
- **KULLANICI KONTROLÜ GEREKLİ** — Mevcut BC006 klasörü ile [BC-TEST-007](02_ChatGPT_Plugin/LOCAL_TEST.md) yerel kaynak görünürlüğünü kontrol et. Yeni kurulum yapma. Normal Chat doğrulanmadan ve sentetik paylaşım izni alınmadan sahne verisi gönderilmeyecek.
