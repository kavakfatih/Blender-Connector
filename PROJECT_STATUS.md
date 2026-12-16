# Proje durumu

16 Aralık 2026 · Windows x64 öncelikli · FAZ 05, 05H ve 05I açık · ONAY 01–03 bekliyor.

- BC-TEST-007 referans dalı `phase-05-windows-bc-test-007`, taban `phase-05-mcp-diagnostics` / `728baba`. Desktop ve eklenti v0.0.7, MCP v0.0.8 geliştirme sürümü, bağımsız Windows Probe v0.0.3.
- [BC-TEST-003](07_Reports/BC-TEST-003.md) kullanıcı kaydı Windows yerel eşleştirme ve üç nesne okumasını doğruluyor. [BC-TEST-006](07_Reports/BC-TEST-006_RESULT.md) hedef Windows EXE için başarılı PowerShell sonucu içeriyor.
- [FAZ 05 teknik raporu](07_Reports/PHASE_05_MCP_DIAGNOSTICS.md) 60 test, MCP SDK, sentetik başsız Blender 4.5.18 LTS, Windows paketleme ve araç keşfi kanıtlarını ayırıyor. Geçersiz istek kimliğinin adaptörü kapatması düzeltildi.
- Windows x64 CI üzerinde Codex 0.178.0 yerel katalogdan bağımsız EXE’yi başlattı, tek aracı buldu ve gerçek connector_ping çağrısını doğruladı. Codex yalnızca test aracıdır.
- Engeller halen gerçek ChatGPT araç keşfi, hedef oturumda yerel yürütme ve kullanıcı onaylı eşleştirme aktarımı. [BC-TEST-004](07_Reports/BC-TEST-004.md) ve [005](07_Reports/BC-TEST-005_RESULT.md) ile gözlenen UI ve yetki durumu farkı açıklanmadı. Paket kaydı çalıştırma kanıtı sağlamıyor.
- [BC-TEST-007 Windows sonuçları](07_Reports/BC-TEST-007_RESULT.md) 61 test, mevcut BC006 EXE'si ve yeniden paketlenen katalogla gerçek stdio ping, Codex aracından ayrı Windows yanıtı, başsız Blender 5.3.1 üzerinden gerçek MCP sahne okuması ve v0.0.7 pilot hizmetinin görsel kontrolünü kaydediyor.
- **BC-TEST-007 engelli** — ChatGPT Desktop `26.1212.5555.0` x64 Çalışma ekranında Windows Probe seçilebilir. Yalnızca Windows Probe seçilerek yapılan kullanıcı denemesinde `connector_ping` oturumda kullanılamadı. Araç kartı, sunucu yanıtı ve istemcinin EXE'yi başlattığına dair kanıt bulunmuyor. Sonraki kontrol aynı hesap ve çalışma alanında yerel yürütme ve özel stdio eklenti desteği. Normal Chat için T00-01 ve FAZ 05 açık.
- **FAZ 05H WebMCP** — `phase-05h-windows-webmcp`, taban `7fe62de`. Windows loopback prototipi Codex'in yerleşik tarayıcısında gerçek keşif ve çağrıyı doğruladı. ChatGPT Desktop Çalışma `BC-05H-WORK` çağrısı geçti. Normal Sohbet `BC-05H-CHAT` denemesi tarayıcı bağlamı hatasıyla durdu. Normal Sohbet (T00-01) açık. [Teknik rapor ve adaptasyon tasarımı](07_Reports/PHASE_05H_WEBMCP.md)

- **FAZ 05I — normal Sohbet önceliği:** normal sohbetten Browser list_tabs doğrudan aynı kaynak bağlamı hatasıyla durdu. Work adaptasyonu beklemede. Özel MCP ekleme yetkisi kontrolü bekliyor; tünel/uzak servis kurulmadı. [05I erişim önkoşulu ve test](07_Reports/PHASE_05I_NORMAL_CHAT.md)

- **BC-TEST-008 PASS:** OpenAI Docs Test özel uzak MCP uygulaması 5 salt okunur araçla etkin; normal sohbetten gerçek search_openai_docs ve fetch_openai_doc çağrıları başarılı. Yerel Windows yanıtı henüz yok. Platform tünel yetkisi ve kullanıcı onayı bekliyor.
