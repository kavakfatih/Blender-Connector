# FAZ 05I — Normal ChatGPT sohbeti: erişim önkoşulu

16 Aralık 2026 · Başlangıç phase-05h-windows-webmcp / a4a1a1d4b3b543fb8a00e5dca55ad1f44cee5389 · Windows öncelikli.

**Güncel durum (17 Aralık 2026): BC-TEST-009 PASS; normal sohbetten sentetik yerel Windows çağrısı doğrulandı.** Aşağıdaki önceki engel kayıtları tarihsel kanıttır; canlı Blender entegrasyonu açık. Kullanıcının önceliği normal Sohbet; Work geliştirmesi beklemede. Bu çalışma ChatGPT'nin normal sohbetinden doğrudan yürütüldü, Codex görevi başlatılmadı.

## Yeni doğrudan gözlem (BC-05I-CONTEXT)
Normal Sohbet'te mevcut Browser list_tabs çağrısı yapıldı. Sonuç:
```text
UNKNOWN: Error code: UNKNOWN; Error: RuntimeException: Browser access requires the originating browser context. Open ChatGPT in the browser with the connected extension and try again.
```
Bu çağrı Connector'ın HTTP sunucusuna veya WebMCP callback'ine erişmeden hata verdi. İstemci tarafında tarayıcı bağlamı önkoşulu karşılanmadı. Connector kaynak kodunda bu hatanın giderilebileceğine ilişkin kanıt yok. Hatanın tüm normal sohbetlere veya tüm hesaplara genellenmesi doğru değildir. Bu oturumda connector_ping veya Windows terminal/Blender aracı keşfedilmedi; yerel işlem yürütülmedi. Hata metnindeki Chrome önerisi WebMCP desteği kanıtı değildir.

Windows Probe v0.0.3 özel USER paketi hâlâ mevcut. İzin okuması status=not_installed döndürdü. Bu, BC-TEST-007'deki UI seçimiyle farklı bir backend gözlemidir; kesin kurulum/plan/kök neden kanıtı değildir. Arama bu özel Probe'u döndürmedi; arama kapsamı tüm özel paketleri garanti etmiyor. Hiçbir eklenti veya izin değiştirilmedi. Mevcut Adam araçlarının katalogda bulunması normal sohbet için üçüncü taraf entegrasyon örneğidir; Adam'ın özel önizleme yetkisi bizim özel paketimize aktarılmaz.

## Güncel resmî kaynak ve karar
- [Site Tools](https://learn.chatgpt.com/docs/webmcp): araçlar kaynak sayfa ve kayıtla bağlı; yalnızca masaüstü yerleşik tarayıcısında. [Tarayıcı kılavuzu](https://help.openai.com/en/articles/20001277-using-the-built-in-browser-in-the-chatgpt-desktop-app) tarayıcı açma adımlarında Work/Codex belirtir. [Site Tools yardım](https://help.openai.com/en/articles/20001423-using-site-tools-in-the-chatgpt-desktop-app) hesap ve model koşullarını belirtir. Work sonucu korunur, normal sohbet çözümü olarak kabul edilmez. Aynı başarısız bağlam testini döngüsel tekrarlama.
- [Desktop-only plugins](https://developers.openai.com/plugins/deploy/desktop-only): stdio için yerel yürütme bağlamı gerekir; yayımlama başvurusu onaylı iş ortaklarıyla sınırlı. Bu yayımlama şartı özel paket hatasının kesin nedeni değildir.
- [Custom MCP](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt): web üzerinde tam özel MCP desteği Business/Enterprise/Edu için belgeleniyor; hesap/çalışma alanı yetkisi ayrıca doğrulanmalı. Kişisel Plus hesabında aynı yetki varsayılmaz.
- [Connect and test](https://developers.openai.com/plugins/deploy/connect-chatgpt): erişilebilir HTTPS Streamable HTTP veya Secure MCP Tunnel; ardından yeni sohbette @plugin ve gerçek araç çağrısı.
- [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels): içeriden dışarı HTTPS; yerel stdio/HTTP'ye iletir. Platform tunnel kimliği, runtime anahtarı ve Platform/ChatGPT ayrı izinleri gerektirir. Özel bağlantı içindir; kamuya yayımlama yerine geçmez. Yerel sunucuyu internete açmadan mevcut stdio adaptörünü yeniden kullanabilecek adaydır. Veri ChatGPT'ye gider; sıfır maliyet veya mevcut Plus desteği varsayılmaz.
- [Adam hosted MCP](https://docs.adam.new/mcp/connect) Streamable HTTP, OAuth 2.1/PKCE. [Adam plugin](https://docs.adam.new/mcp/plugin) özel önizleme. Ayrı cihaz eşleme katmanı vardır. Adam'ın özel ağ taşıması veya platform onay ayrıntıları belgelenmemiştir.

## BC-05I-ENTITLEMENT — tarihsel kullanıcı kontrolü
Aynı hesabın normal ChatGPT web/desktop Plugins ekranında + menüsünde **Add custom MCP server / Özel MCP sunucusu ekle** seçeneği görünüyor mu? Yalnızca görünürlüğü bildir; bağlantı oluşturma, abonelik veya izin değiştirme, anahtar paylaşma yok. Seçenek yoksa veya engelliyse resmî destekten kişisel hesapta normal sohbet özel MCP erişimi ve onaylı dağıtım yolu teyit edilmeden uzak altyapı kurulmaz. Seçenek görünürse bu da çalışma garantisi değildir: önce ayrı onaylı salt okunur genel dokümantasyon MCP kontrolü, sonra varsa Tunnel uygunluğu ve maliyet/izin incelemesi, son olarak yerel sentetik Probe için ayrı tünel onayı. Gerçek araç çıktısı ve yerel işlem kanıtı zorunlu. Yeni HTTP sunucusu ancak gerekirse geliştirilir; Tunnel stdio desteği nedeniyle ilk aday mevcut Probe'dur.

## İlk inceleme sırasındaki kabul ve geri dönüş
T00-01, FAZ 05/05H/05I, ONAY 01–03 açık. Normal sohbetten gerçek yerel Windows yanıtı (sentetik challenge, runtime, işlem kanıtı) olmadan Blender'a veri erişimi veya yazma eklenmez. Önceki 64 test CI kanıtı değişmedi; bu oturumda tekrar çalıştırılmadı. Çalışma belge ve erişim tanısı ile sınırlıdır, üretim kodu değiştirilmedi. Harici hizmet, tünel, ücretli API, Windows kurulum veya Blender işlemi yok. Geri dönüş: bu dalı birleştirmeden referans dala dön. Windows onayı olmadan macOS'a geçilmez.

## BC-TEST-008 — PASS (uzak salt okunur MCP, normal Sohbet)

16 Aralık 2026. Kullanıcı özel MCP ekleme seçeneğinin mevcut olduğunu doğruladı ve OpenAI Docs Test uygulamasını https://developers.openai.com/mcp ile oluşturdu. Paylaşılan ayarlar ekranında uygulama etkin, 5 read araç mevcut. Bu sohbetten gerçek OpenAI Docs Test search_openai_docs çağrısı (query: Secure MCP Tunnel connect ChatGPT private plugin local stdio runtime key requirements, limit: 4) başarılı oldu; nbHits=525, dört sonuç döndü. Ardından fetch_openai_doc çağrısı https://developers.openai.com/api/docs/guides/secure-mcp-tunnels sayfasının Markdown içeriğini başarıyla döndürdü. Bu iki çağrı gerçek bağlayıcı çağrısıdır, web araması veya tahmin değildir. Ekran görüntüsü depoya eklenmedi. Araçlar normal sohbet bağlamında kullanılabildi. Bu sonuç özel uzak salt okunur MCP erişimini kanıtlar; yerel Windows veya Blender bağlantısını kanıtlamaz.

**Sıradaki kontrol:** Platform tunnel settings (https://platform.openai.com/settings/organization/tunnels) görünürlüğü ve tünel oluşturma yetkisi. Resmî güncel kılavuz kişisel Platform kuruluşunu da açıklıyor. Manage ve Read oluşturma; Use ve Read yürütme için gerekli. Platform ve ChatGPT bağları ayrıca doğrulanmalı. Kullanıcı onayı olmadan tünel oluşturulmaz, ücretli işlem yapılmaz, anahtar alınmaz. İlk tünel testi sadece mevcut Windows Probe v0.0.3 sentetik ping aracıyla yapılacak; Blender eşleştirmesi yok. Tünelin maliyeti ve hesap uygunluğu henüz doğrulanmadı. FAZ 05I ve T00-01 açık.


## BC-TEST-009 — PASS (17 Aralık 2026)

[Gerçek normal sohbet Windows tünel testi ve ham araç yanıtı](BC-TEST-009_RESULT.md). T00-01 sentetik erişim testi geçti; önceki erişim engeli bu test düzeneği için aşılmıştır. Canlı Blender erişimi henüz yok. FAZ 05 ürün entegrasyonu ve ONAY 01–03 açık.
