# BC-TEST-001 — Araç erişim engeli

Tarih: 2026-12-16. Probe 0.0.2. Durum: BLOCKED — TOOL NOT AVAILABLE.

Kullanıcının ilettiği test: kişisel eklenti metadata sorgusu başarılı; @ etiketleme başarılı; connector_ping araç keşfi [].
Bu oturumda bağımsız tekrar: aynı sürüm/PRIVATE/USER metadata ve paket dosyaları okundu; connector_ping araç keşfi [].
Parametre gönderilemedi; sunucu cevabı, yerel süreç başlangıcı, MCP initialize ve Blender bağlantısı doğrulanmadı. Eklenti metadata çıktısı MCP sunucu çıktısı değildir.

## Teşhis
Manifestte stdio, python3, PLUGIN_ROOT/server/probe.py ve cwd bulunuyor. Legacy .mcp.json da aynı başlatma komutuna sahip. Bu statik kontrol istemcinin gerçekten başlattığını kanıtlamaz. Olası nedenler: sohbet yüzeyi/yerel yürütme yetkisi, yerel kurulum/etkinleştirme, Python PATH veya süreç/protokol hatası. Hangi nedenin geçerli olduğu bilinmiyor. Kodun değiştirilmesi bu aşamada kanıta dayanmıyor.

## Kontrollü yeniden test
Hedef: en son ChatGPT Desktop, normal yerel sohbet (Codex değil). Mevcut hesap eklentisini desteklenen yerel sohbette etkinleştir; başarısızsa repo marketplace üzerinden aynı Probe'u yükle. Repo marketplace dosyası .agents/plugins/marketplace.json; kaynak ./02_ChatGPT_Plugin/probe. Yeni sohbet aç ve gerçek connector_ping çağrısını dene. İki aynı isimli kurulum varsa birini etkin tut ve kaynağı kaydet.
Python3 erişimi yerel çalıştırıcıdan doğrulanmalı. Yerel stdio başlatma/initialize hatası varsa logdaki hata kodunu kaydet; anahtar veya hassas yol paylaşma. Ayrıntı: 02_ChatGPT_Plugin/LOCAL_TEST.md.
Kaynaklar: https://developers.openai.com/plugins/deploy/desktop-only ; https://developers.openai.com/plugins/build/plugins ; https://help.openai.com/en/articles/20001497-troubleshooting-plugins-and-apps-in-chatgpt .
Yerel katalog eklenmesi statik olarak doğrulandı; masaüstü kurulum/çalıştırma test edilmedi. FAZ 00 ve PR #1 açık. Halihazırdaki kişisel eklenti değiştirilmedi; main korunuyor.
