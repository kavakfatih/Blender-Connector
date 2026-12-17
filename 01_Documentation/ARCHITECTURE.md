# Mimari — Rev.00

## Hedef mimari (öneri; FAZ 00 doğrulamasına tabi)
ChatGPT sohbeti → ChatGPT eklenti/araç katmanı → MCP server → yerel Blender add-on → bpy.
Sonuçlar ters yönde yapılandırılmış veri ve desteklenen görsel formatlarla döner.

| Bileşen | Sorumluluk |
|---|---|
| ChatGPT katmanı | Doğal dil, araç keşfi, kullanıcı onayları, sonuç değerlendirme |
| MCP server | Şema doğrulama, yetkilendirme, zaman aşımı, hata kodları, komut ve sonuç aktarımı |
| Blender add-on | Yerel bağlantı, Blender ana iş parçacığında bpy işlemi, kontrollü sahne okuma/düzenleme |
| Testler | Mock/ünite, protokol, gerçek Blender ve uçtan uca ChatGPT testleri |

## Kararlar
- Yerel masaüstü bağlantısı önceliklidir; web sohbeti desteği ayrı olarak doğrulanmalıdır. Yerel MCP erişimi mevcut değilse uzaktan bağlantı ancak ayrı tasarım ve onayla değerlendirilir.
- Blender 4.5 LTS başlangıç hedefi; Windows/macOS bağımsız kabul testleri.
- Python + standart MCP; Blender içi bpy yalnızca ana iş parçacığında çağrılır. Kuyruk ve sınırlı zaman aşımı kullanılır.
- Mevcut açık kaynak aday: https://github.com/ahujasid/blender-mcp (adres, lisans, sürüm ve protokol FAZ 00 kapsamında doğrulanacak). Gereksiz yeniden yazımdan kaçın.
- Yerel TCP 127.0.0.1, port 9876 başlangıç adayı; çakışma ve yetkisiz erişim test edilmeden sabitlenmez. MCP taşıması istemci yeteneğine göre seçilir.
- MVP araçları: connection_status, scene_info, create_test_ring / update_dimensions, capture_viewport, save_copy. İsimler taslak. Genel Python çalıştırma varsayılan kapalı.
- Her araç yanıtı işlem kimliği, durum, veri/hata, sürüm ve mümkünse kaynak sahne kimliği içerir. Gizli dosya yolları/kimlik bilgileri varsayılan olarak paylaşılmaz.
- Kaydetme yeni dosyaya yapılır; render ve ağır işler için açık onay ve iptal mekanizması gerekir.

## Açık kararlar
ChatGPT istemci desteği, kimlik doğrulama yöntemi, görsel dönüş biçimi, paket manifesti ve dağıtım modeli, Blender add-on lisansı ve açık kaynak bağımlılıkları. Lisans belirlenene kadar üçüncü taraf kodu kopyalanmaz.

## FAZ 05K kontrollü modelleme (öneri)
[05K.01 tasarım ve kabul kapıları](PHASE_05K_CONTROLLED_MODELING.md). 05J salt okunur davranışı korunur. Normal sohbet write-class probe başarısı ve yerel izin kapısı olmadan canlı Blender mutasyonu yapılmaz. Bu tasarım henüz uygulanmadı.
