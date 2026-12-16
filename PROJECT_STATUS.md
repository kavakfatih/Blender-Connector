# Proje durumu
- 2026-12-16 — v0.0.7 Windows pilot adayı, main v0.0.1 korunuyor.
- FAZ 00: BLOCKED; gerçek ChatGPT MCP aracı erişilemiyor.
- v0.0.6: Windows/Linux 42/42 CI OK; macOS kuyrukta.
- FAZ 04B: Blender thread riskine karşı ana-thread nonblocking bridge; gerçek headless Blender smoke, Windows portable build, frozen self-test, SHA256 ve pilot yönergesi kaynak kodu eklendi. Yeni test, paket ve gerçek GUI henüz doğrulanmadı.
- Dal: phase-04-pilot-package. Kullanıcı kurulumu ancak artifact ve test kanıtı hazır olunca istenecek.
- ONAY 01–03 bekliyor; ChatGPT entegrasyonu yok. İmzalı/nihai dağıtım yok.

## Pilot doğrulama güncellemesi
- v0.0.7 Windows/Linux 42/42 başarılı; gerçek headless Blender 4.5.0 testi başarılı, Windows EXE ve frozen self-test başarılı; artifact 17012657207 hazır. macOS bekliyor.
- KULLANICI KONTROLÜ GEREKLİ: gerçek Windows GUI ve Blender eşleştirme testi; PILOT_TR.md. ChatGPT MCP blokeri açık, nihai kabul yok.
- Kanıt: 07_Reports/PHASE_04B_PILOT_VALIDATION.md. Derlenen kaynak commit 2c6b41055c17056311d61cd53324f954b6e559cb. Bu belge değişikliği paket içeriğini değiştirmez.

## BC-TEST-003 — Windows kullanıcı pilotu
- Kullanıcı ekran görüntüsü: v0.0.7 GUI, Blender Connected, başarılı eşleştirme ve üç objelik gerçek sahne okuma. Görüntüyle desteklenen yerel test başarılı.
- Kesme/yeniden bağlanma, kullanıcı Blender tam sürümü, macOS ve gerçek ChatGPT MCP doğrulanmadı. ONAY 01 bekliyor.
- Kanıt: 07_Reports/BC-TEST-003.md. Sonraki iş FAZ 05 salt-okunur MCP entegrasyonu; kullanıcıdan şu an yeni kurulum istenmiyor.
