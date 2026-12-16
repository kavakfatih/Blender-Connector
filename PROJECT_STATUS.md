# Proje durumu
- 2026-12-16 — v0.0.8 MCP geliştirme adayı; main v0.0.1 korunuyor. Kullanıcının v0.0.7 Windows pilotu değişmedi.
- FAZ 04B: BC-TEST-003 kullanıcı ekran görüntüsü ile GUI, eşleştirme ve üç objelik sahne okuma başarılı. Lifecycle ve macOS açık.
- FAZ 05: üç salt-okunur MCP aracı, stdio adapter ve 12 yeni test eklendi; CI bekliyor. Yerel host pairing handoff henüz yok.
- FAZ 00/05 gerçek ChatGPT aracı hâlâ erişilemiyor; docs/plan/yüzey sınırlaması raporlandı. Public tunnel veya plan değişikliği yok.
- Dal phase-05-mcp-integration; ONAY 01–03 bekliyor.
- Sonraki: CI kanıtı, hedef istemcide gerçek araç keşfi; kullanıcı kontrolü gerektiğinde açıkça bildir.

## FAZ 05B
- v0.0.8 Windows/Linux 54/54 CI OK; macOS pending. Real ChatGPT invocation still absent.
- Probe private metadata exists; permissions query says not_installed. Root cause unknown.
- KULLANICI KONTROLÜ GEREKLİ: check existing Probe installation and supported local thread, then actual BC-TEST-004 ping if possible. No new desktop build needed.
- Evidence: 07_Reports/BC-TEST-004.md. Main and gate approvals unchanged.

- BC-TEST-004 UI kanıtı: Probe detay sayfasında Şimdi dene, Ayarlar ve Blender-probe MCP satırı görünüyor. Kurulum/çalışma durumu kesin değil. İzin sorgusu tekrar not_installed; araç yok. Sonraki kullanıcı kontrolü: MCP satırındaki dişli menüsü; ayar değişikliği yok.
