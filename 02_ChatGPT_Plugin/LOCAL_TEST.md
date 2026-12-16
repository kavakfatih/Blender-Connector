# BC-TEST-007 — Mevcut yerel kaynağın görünürlüğü

**KULLANICI KONTROLÜ GEREKLİ**

Hedef Windows PC'de mevcut BC006 klasörünü kullan. ChatGPT Desktop'ta yerel proje açılabiliyorsa, içinde `.agents/plugins/marketplace.json` bulunan klasörü aç. Eklenti dizininde bu yerel kaynak ve **Blender Connector Probe Windows v0.0.3** görünüyor mu? Yerel proje seçilemiyorsa veya kaynak görünmüyorsa burada dur. Yalnızca Desktop sürümünü, Chat/Work bağlamını, yerel seçenek ve katalog görünürlüğünü bildir. Yeniden kurma, global ayarları değiştirme, izin genişletme veya güvenlik uyarısını geçme.

Kaynak görünüyorsa ve eklenti zaten etkinse yeni yerel oturumda o kaynağı seç. Şu sentetik isteği kullan.

> connector_ping aracını challenge değeri BC-TEST-007 ile gerçekten çağır. Araç yoksa çalıştırılmadığını belirt.

Araç kartı ve gerçek araç yanıtında status ok, aynı challenge, Windows, probe_version 0.0.3 ve blender_connected false beklenir. Modelin ürettiği örnek JSON kanıt sayılmaz. İstemci hata verirse oluştuğu adımı ve hassas kısımları temizlenmiş hata kodunu kaydet. Anahtar, kişisel dosya yolu, hesap kimliği, sahne veya firma verisi paylaşma.

Work sonucu yalnızca o bağlamı doğrular. Normal Chat için T00-01 ayrı kalır. Blender'ı veya Desktop tanı servisini başlatmak gerekmez. Kaynak bulunmazsa önce resmî destekle hedef istemci ve çalışma alanı politikasını doğrula. Yeni ZIP kurmak bu kontrolün parçası değil.

Önceki v0.0.2 prosedürü [geçmişte](https://github.com/kavakfatih/Blender-Connector/blob/b379c1a384330d3425af65a395f19b2f4a25eee4/02_ChatGPT_Plugin/LOCAL_TEST.md) korunuyor.
