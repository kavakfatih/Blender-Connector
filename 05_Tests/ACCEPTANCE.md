# Kabul test planı

Durum: Taslak; hiçbir entegrasyon testi henüz çalıştırılmadı.

| Test | Beklenen |
|---|---|
| T00-01 | Hedef ChatGPT sohbeti gerçek MCP ping yanıtını gösterir; istemci, hesap ve sürüm kaydedilir. |
| T00-02 | Mevcut Blender MCP lisansı, kaynak sürümü ve kullanılacak taşıma belgelenir. |
| T01-01 | Bağlı / bağlantısız durum ve sürüm doğru; yeniden bağlanma çalışır. |
| T02-01 | Sentetik sahnedeki isim, tip, hiyerarşi, boyut, birim ve malzemeler Blender ile eşleşir. |
| T03-01 | Test halkası: dış çap 100 mm, iç çap 25 mm, yükseklik 30 mm; ölçü toleransı önerisi ±0.1 mm. |
| T03-02 | Dış çap 120 mm yapılır; iç çap ve yükseklik korunur, topoloji kontrol edilir. |
| T03-03 | Gerçek viewport görüntüsü sohbet içinde gösterilir; temsili görüntü kabul edilmez. |
| T03-04 | Connector_Test_Rev01.blend ayrı konuma kaydedilir ve açılabilir; kaynak dosya değişmez. |
| TS-01 | Yetkisiz istek, dışa açık bağlantı, geçersiz parametre, aşırı istek ve dizin dışı yazma reddedilir. |
| TS-02 | Timeout/kopma sonrası belirsiz değişiklik otomatik tekrarlanmaz. |
| TP-01 | Windows ve macOS gerçek Blender oturumları ayrı test edilir. |

Her test için tarih, platform, Blender/istemci sürümü, commit SHA, giriş, beklenen/gerçek sonuç, geçti/kaldı/engelli ve kanıt kaydedilir. Mock ile gerçek uçtan uca sonuç karıştırılmaz.
