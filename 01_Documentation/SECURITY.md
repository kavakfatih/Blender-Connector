# Güvenlik

- Varsayılan bağlanma adresi loopback; ağ üzerinden doğrudan erişim veya kontrolsüz tünel yasak. Yerel bağlantıda da oturum doğrulaması, yetki kontrolü ve komut sınırı tasarlanmalıdır.
- Salt okuma ve görsel alma ayrı yetkiler; değişiklikler tipli araçlar ve açık kullanıcı talimatıyla. Serbest Python/shell, genel dosya sistemi ve ağ erişimi varsayılan kapalı.
- Blender ana iş parçacığı dışında bpy çağrısı yapma. Sınırlı kuyruk, giriş boyutu ve süre. Timeout sonrası işlemin gerçekten iptal edildiğini doğrulamadan tekrar değişiklik yapma.
- Dosya yazımı izinli proje çıktı diziniyle sınırlandırılır; yol geçişi, symlink ve overwrite kontrolleri uygulanır.
- Ana sahne silme, kaynak üzerine yazma, harici servise veri gönderme ve nihai ağır render açık kullanıcı onayı gerektirir. Render başlamadan önce çıktı, kaynak bütçesi ve iptal seçeneği belirtilir.
- ChatGPT'ye dönen sahne verileri ve görüntüler buluta aktarılabilir; hassas veri için açık izin ve sentetik test sahnesi. Token, kişisel yol ve gizli bilgi loglanmaz.
- Bağımlılıklar sabit sürüm ve lisans kaydı ile; kurulum/kaldırma geri alınabilir. Git geçmişinde kimlik bilgisi saklanmaz.
- Güvenlik kontrolü yalnızca metin filtresine dayanmaz; genel kod çalıştırma gerekiyorsa ayrı risk değerlendirmesi ve yetki.
