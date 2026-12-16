# Geliştirme ajanı kuralları

1. Her oturuma PROJECT_STATUS.md, mimari, güvenlik, yol haritası ve ilgili testleri okuyarak başla. Git durumunu ve son commit'i kontrol et.
2. FAZ 00–03 kapsamında rutin geliştirme, test, hata düzeltme ve dokümantasyon kararlarını mevcut gereksinimler içinde otonom yürüt. Fazları sırasıyla ilerlet.
3. Kabul kriterleri ve test kanıtı olmadan fazı tamamlanmış işaretleme. Mock, başsız Blender ve gerçek kullanıcı oturumu testlerini ayrı raporla.
4. Geliştirmeyi ayrı branch'lerde yap; küçük anlamlı commit'ler ve PR'lar kullan. Force push veya geçmiş silme yapma. Ana dalı çalışan/onaylı durum için koru.
5. Her değişiklikte kapsam, test komutları/sonuçları, açık hatalar, geri dönüş yöntemi ve sonraki adımı kaydet. PROJECT_STATUS.md ve CHANGELOG.md güncel olsun.
6. Yerel erişim/kurulum, yeni dış servis, kritik mimari değişikliği, veri aktarımı, orijinal dosya üzerine yazma ve yüksek maliyetli render için kullanıcı yetkisi al. Onay 01 (v0.1), Onay 02 (v0.2), Onay 03 (v1.0) sınırlarını aşma.
7. Gerçek Blender projesine dokunmadan önce açık sahneyi doğrula; sentetik test sahnesi ve yeni dosya kullan. Gizli bilgiler, şirket CAD dosyaları, anahtarlar ve gerçek müşteri verileri depoya eklenmez.
8. Açık kaynak bileşenlerinin lisansını ve sabit sürümünü doğrulamadan kod kopyalama. Yerel MCP desteğini hesap, istemci ve hedef sohbet modu bazında doğrula; yalnızca Codex'te çalışması başarı değildir.
9. Yetki/araç eksikliği varsa açıkça raporla; arka planda devam edildiğini veya çalıştırılmamış testlerin başarılı olduğunu iddia etme.
