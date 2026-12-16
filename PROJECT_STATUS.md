# Proje durumu

17 Aralık 2026 · Windows x64 öncelikli · BC-TEST-009 PASS, T00-01 PASS (sentetik) · FAZ 05 ürün entegrasyonu açık · ONAY 01–03 bekliyor.

- BC-TEST-007 referans dalı `phase-05-windows-bc-test-007`, taban `phase-05-mcp-diagnostics` / `728baba`. Desktop ve eklenti v0.0.7, MCP v0.0.8 geliştirme sürümü, bağımsız Windows Probe v0.0.3.
- [BC-TEST-003](07_Reports/BC-TEST-003.md) kullanıcı kaydı Windows yerel eşleştirme ve üç nesne okumasını doğruluyor. [BC-TEST-006](07_Reports/BC-TEST-006_RESULT.md) hedef Windows EXE için başarılı PowerShell sonucu içeriyor.
- [FAZ 05 teknik raporu](07_Reports/PHASE_05_MCP_DIAGNOSTICS.md) 60 test, MCP SDK, sentetik başsız Blender 4.5.18 LTS, Windows paketleme ve araç keşfi kanıtlarını ayırıyor. Geçersiz istek kimliğinin adaptörü kapatması düzeltildi.
- Windows x64 CI üzerinde Codex 0.178.0 yerel katalogdan bağımsız EXE’yi başlattı, tek aracı buldu ve gerçek connector_ping çağrısını doğruladı. Codex yalnızca test aracıdır.
- Önceki yerel katalog yönteminde gözlenen engeller gerçek ChatGPT araç keşfi, hedef oturumda yerel yürütme ve kullanıcı onaylı eşleştirme aktarımıydı. [BC-TEST-004](07_Reports/BC-TEST-004.md) ve [005](07_Reports/BC-TEST-005_RESULT.md) ile gözlenen UI ve yetki durumu farkı açıklanmadı. Paket kaydı çalıştırma kanıtı sağlamıyor.
- [BC-TEST-007 Windows sonuçları](07_Reports/BC-TEST-007_RESULT.md) 61 test, mevcut BC006 EXE'si ve yeniden paketlenen katalogla gerçek stdio ping, Codex aracından ayrı Windows yanıtı, başsız Blender 5.3.1 üzerinden gerçek MCP sahne okuması ve v0.0.7 pilot hizmetinin görsel kontrolünü kaydediyor.
- **BC-TEST-007 engelli** — ChatGPT Desktop `26.1212.5555.0` x64 Çalışma ekranında Windows Probe seçilebilir. Yalnızca Windows Probe seçilerek yapılan kullanıcı denemesinde `connector_ping` oturumda kullanılamadı. Araç kartı, sunucu yanıtı ve istemcinin EXE'yi başlattığına dair kanıt bulunmuyor. Sonraki kontrol aynı hesap ve çalışma alanında yerel yürütme ve özel stdio eklenti desteği. Bu yöntem başarısız kaldı; güncel T00-01 sonucu BC-TEST-009 satırındadır.
- **FAZ 05H WebMCP** — `phase-05h-windows-webmcp`, taban `7fe62de`. Windows loopback prototipi Codex'in yerleşik tarayıcısında gerçek keşif ve çağrıyı doğruladı. ChatGPT Desktop Çalışma `BC-05H-WORK` çağrısı geçti. Normal Sohbet `BC-05H-CHAT` denemesi tarayıcı bağlamı hatasıyla durdu. Bu WebMCP yönteminde normal sohbet başarısız kaldı. [Teknik rapor ve adaptasyon tasarımı](07_Reports/PHASE_05H_WEBMCP.md)

- **FAZ 05I — normal Sohbet önceliği:** normal sohbetten Browser list_tabs doğrudan aynı kaynak bağlamı hatasıyla durdu. Work adaptasyonu beklemede. Bu ilk inceleme sırasında özel MCP ekleme yetkisi bekliyordu. [05I erişim önkoşulu ve test](07_Reports/PHASE_05I_NORMAL_CHAT.md)

- **BC-TEST-008 PASS:** OpenAI Docs Test özel uzak MCP uygulaması 5 salt okunur araçla etkin; normal sohbetten gerçek search_openai_docs ve fetch_openai_doc çağrıları başarılı. Bu aşamada yerel Windows yanıtı henüz yoktu.

- **BC-TEST-009 PASS:** özel Secure MCP Tunnel v0.0.23 + BC006 Windows Probe v0.0.3; normal sohbetten gerçek connector_ping yanıtı status=ok, challenge=BC-TEST-009, runtime_os=Windows, blender_connected=false. T00-01 sentetik erişim geçti. Sonraki adım FAZ 05J salt okunur Blender adaptörü, kullanıcı onaylı eşleştirme. [Test sonucu](07_Reports/BC-TEST-009_RESULT.md). Work/Codex/Adam kullanılmadı; canlı Blender entegrasyonu ve Windows ürün kabulü bekliyor.

- **FAZ 05J — Windows read-only tunnel pilot, v0.0.9 candidate:** separate branch from BC-TEST-009, existing loopback bridge reused. Frozen adapter and local-only foreground launcher; three read-only tools; runtime key removed from adapter environment; no secret in command/profile. New Windows packaging workflow and frozen test suite. CI and live user test not yet verified; no local installation or scene access. [Pilot instructions](06_Installers/Windows/READ_ONLY_PILOT.md).
