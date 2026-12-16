# Geliştirme fazları

| Faz | Kapsam | Kabul |
|---|---|---|
| 00 | Fizibilite | Hedef sohbet modunda MCP çağrısı ve gerçek yerel bağlantı yolu kanıtı; lisans/istemci/OS uyumluluk kararı |
| 01 | Bağlantı | Sürüm ve sağlık kontrolü, bağlantı kopma ve tekrar bağlanma |
| 02 | Sahne okuma | Gerçek Blender sahnesi ve birim/obje verilerinin doğruluğu |
| 03 | MVP | Test geometrisi, boyut revizyonu, görsel geri dönüş, ayrı dosya kaydı |
| 04 | Modelleme | Tipli obje, transform, koleksiyon, modifier ve seçili CAD aktarım araçları |
| 05 | Animasyon | Keyframe, hiyerarşi, kamera, ışık, malzeme ve zaman çizelgesi |
| 06 | Render/dosya | Önizleme ve kontrollü çıktı, iptal, revizyon ve kayıt |
| 07 | Güvenlik/uyumluluk | Yetki/olumsuz testler, platform ve sürüm matrisi |
| 08 | Paketleme | Kurulum/kaldırma ve temiz ortamdan yeniden üretilebilir test |

ONAY 01 — v0.1.0, FAZ 00–03.
ONAY 02 — v0.2.0, FAZ 04–06.
ONAY 03 — v1.0.0, FAZ 07–08.

Her faz: tasarım → kod → test → düzeltme → tekrar test → kanıt → durum güncelleme. Faz geçişinde engel varsa sonraki fazı tamamlanmış gösterme.
