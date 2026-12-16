# FAZ 05H — Windows WebMCP fizibilitesi

16 Aralık 2026 · ChatGPT Desktop Windows `26.1212.5555.0` x64 · Dal `phase-05h-windows-webmcp` · Taban `7fe62de78f8320aea3e35feb24c52b65b015f967`

**ChatGPT Desktop Çalışma'da yerel WebMCP çağrısı geçti. Normal Sohbet'te engellendi.** Kullanıcı `BC-05H-WORK` çağrısının `ok` yanıtını ve işlem kimliğini paylaştı. Codex bağlamında tarayıcı keşfi ve çağrısı bağımsız olarak geçti. Normal Sohbet, tarayıcı bağlamı hatası nedeniyle çağrı başlatamadı. Normal Sohbet kabulü (T00-01), FAZ 05H ve ONAY 01 açık.

## Teknoloji ve mimari referanslar

- **WebMCP / Site Tools.** WebMCP, güvenli bağlamdaki sayfanın tarayıcıya araç tanımlamasını sağlar. OpenAI'nın uygulaması Site Tools, yerleşik tarayıcıda sayfa kaydına bağlanan çağrılar yapar. Hesap, seçili model, çalışma alanı politikası ve tarayıcı izinleri erişimi belirler. Eski sürüm notlarında Çalışma ve Codex listelenir. Güncel kılavuz ChatGPT ve Codex ifadelerini kullanır. Sohbet ve Çalışma desteği bu cihazdaki gözlemlerle kaydedildi. [OpenAI geliştirici kılavuzu](https://learn.chatgpt.com/docs/webmcp) · [OpenAI istemci kılavuzu](https://help.openai.com/en/articles/20001423-using-site-tools-in-the-chatgpt-desktop-app) · [Sürüm notları](https://learn.chatgpt.com/docs/changelog?date=2026-09-10&index=2)
- **Uygulama sözleşmesi.** Prototip OpenAI kılavuzundaki güncel `document.modelContext.registerTool()` yolunu ve salt okunur araç bilgisini kullanır. Sayfa içi yerel kontrol `getTools()` ve `executeTool()` ile çalışır. Tarayıcının kendi site aracı keşfi ayrı bir yürütme yoludur. [Chrome Imperative API](https://developer.chrome.com/docs/modern-web-guidance/guides/webmcp/agentic-javascript-tools) · [WebMCP taslağı](https://webmachinelearning.github.io/webmcp/)
- **Adam Remote MCP.** Adam, barındırılan Streamable HTTP `/mcp` uç noktasında OAuth 2.1/PKCE ve çalışma alanı izinleriyle isimlendirilmiş araçlar ilan eder. Masaüstü CAD/CAE için çağrı seçilen eşleştirilmiş bilgisayara yönlendirilir. Araç kataloğunun varlığı ile cihazın ve aktif belgenin hazır olması ayrı durumlardır. Connector için bu ayrım, hesap/cihaz yetkisi ve dar tipli araç sınırı tasarım girdisidir. [Adam bağlantı kılavuzu](https://docs.adam.new/mcp/connect) · [Adam doğrudan araçlar](https://docs.adam.new/mcp/direct-tools) · [Masaüstü köprüsü](https://docs.adam.new/integrations/desktop-connector)
- **Açık kaynak Blender MCP.** `mcp-for-blender` 2.6.7 (GPL-3.0-or-later) ve `4cae3ff6fd797c89a04a954a27f837d7dbcebc78` kaynak ağacı incelendi. Ayrı Python MCP süreci, Blender içi socket eklentisiyle konuşur. Bu süreç ayrımı Connector'da mevcut. Referansın genel Python yürütümü, kimlik doğrulamasız eklenti soketi ve telemetri davranışı, Connector'ın izinli salt okunur araç yüzeyinden farklı tasarım kararlarıdır. İnceleme kaynak ve belge düzeyindedir. [Sabit kaynak](https://github.com/ahujasid/mcp-for-blender/blob/4cae3ff6fd797c89a04a954a27f837d7dbcebc78/README.md) · [2.6.7 lisans ve dağıtım kaydı](https://pypi.org/project/mcp-for-blender/2.6.7/)

## Windows test kanıtı

| Kontrol | Gözlenen sonuç |
|---|---|
| Yerel HTTP sunucusu | Windows ağ bağlamında `http://127.0.0.1:8765/` HTTP 200. İlk süreç terminal sandbox'ında dinliyordu, normal Windows tarayıcısına bağlantı zaman aşımına uğradı. Yalnızca loopback sunucusu Windows ağ bağlamında yeniden başlatılınca yerleşik tarayıcı açtı. |
| Gerçek kayıt, keşif ve çağrı | Codex oturumundaki ChatGPT yerleşik tarayıcısı tek salt okunur `connector_ping` kaydını doğru origin ile keşfetti. Gerçek site aracı çağrısı `BC-05H-IAB`, `status=ok`, `transport=webmcp`, `call=1` ve işlem kimliği `1dac0b43-9b3c-4857-8edf-ee19ef11ec6c` döndürdü. İşlem kimliği aynı sayfadaki kayıtla eşleşti. Görsel Windows kontrolü geçti. |
| ChatGPT Desktop Çalışma | Kullanıcı önce sayfa içi `BC-05H-BROWSER` testiyle kayıt ve çağrıyı doğruladı. Ayrı Çalışma sohbetinden yapılan WebMCP araç çağrısı `BC-05H-WORK`, `status=ok`, `transport=webmcp`, `call=1` ve işlem kimliği `1351710b-994f-41c0-94d0-b9a479ae913c` döndürdü. Bu sonuç kullanıcının paylaştığı gerçek çağrı kaydına dayanır. |
| ChatGPT Desktop Sohbet | Kullanıcı loopback sayfasını açtı ve ayrı sekme oturumunda sayfa kaydını gördü. Sohbet üzerinden `BC-05H-CHAT` isteğinde araç erişilebilir listede bulunamadı. Tarayıcı çağrısı `UNKNOWN: Browser access requires the originating browser context.` hatasıyla durdu. İstemci uzantıya bağlı bir tarayıcıdan açmayı önerdi. Sayfa callback'i çalışmadı ve işlem kimliği oluşmadı. Sonuç test edilen sohbet, model ve tarayıcı bağlamına aittir. |
| Tarayıcı izolasyonu | İki gerçek yerleşik tarayıcı sekmesinin WebMCP kayıt kimlikleri ve sekme oturumları farklıydı. İkinci sekmede sayfa içi `getTools/executeTool` çağrısı `BC-05H-BROWSER` ile geçti. Birinci sekmenin işlem kimliği sabit kaldı. İkinci sekme yenilenince kayıt ve oturum kimlikleri değişti, sonuç temizlendi. Boşluk içeren değer gerçek tarayıcı çağrısında reddedildi ve son geçerli sonuç korundu. |
| HTTP güvenlik sınırı | Sabit dosya yolları, IPv4 loopback, birebir Host/Origin, cross-site ve same-site istek reddi, önbellek yasağı, çerçeve ve dış bağlantı kısıtları denetlendi. `GET /mcp` ve depo dosyası isteği 404, POST/PUT/OPTIONS 501. CORS izni veya çerez yok. |
| Derleme ve regresyon | Python `compileall`, Node v24.24.0 `--check` ve Windows CPython 3.13.13 üzerinde 64/64 test geçti. Windows Python 3.11 CI da 64/64 test ve çekirdek öz sınamasını geçti. Üç yeni test gerçek loopback HTTP soketi kullanır. [Windows CI](https://github.com/kavakfatih/Blender-Connector/actions/runs/49898428384/job/153778239570) |
| Blender API / mevcut stdio | Blender 5.3.1 ile ayrı başsız fabrika sahnesi açıldı. Cube, Light ve Camera gerçek `bpy` sahnesinden mevcut MCP adaptörü ve Desktop istemcisi üzerinden okundu. Yeni WebMCP sayfasının bu sürece erişimi yok. |

## Connector'a güvenli uyarlama tasarımı

1. Kullanıcı Desktop uygulamasından geçici bir **salt okunur tarayıcı oturumu** başlatır. Desktop seçilen Blender sahnesini ve kapsamı gösterir. Tarayıcı yalnızca geçici loopback origin'indeki sayfayı açar. Mevcut Blender eklentisi ve ana iş parçacığında oluşturulan snapshot akışı kullanılır.
2. Desktop tarafında güvenilen yerel hizmet mevcut istemciyle eşleşir. Blender eşleşme anahtarı bu süreçte bellekte kalır. Sayfanın yetkisi, aynı origin ile tek sekme oturumuna bağlanmış kısa ömürlü ayrı bir sunucu yetkisi olur. Bu belgede ölçülen rastgele sekme ve işlem kimlikleri kanıt içindir. Yetkilendirme için ayrı, sunucuda doğrulanan bir erişim nesnesi gerekir.
3. İlk araç yalnızca izin verilmiş alanları döndüren tipli bir sahne özeti olur. Mevcut MCP adaptörünün alan listesi yeniden kullanılır. Sunucu origin ve oturum denetimini her çağrıda uygular, istek boyutu ve süreyi sınırlar, geçersiz girdi ve eski yetkileri reddeder. İptal, sekme yaşam döngüsü ve Desktop'taki durdurma düğmesiyle çalışır. Yetkinin süresi, sekmenin kapanış bildirimi kaybolduğunda da işlemeyi durdurur.
4. Gerçek Blender verisinin sohbet bağlamına geçişi ayrı kullanıcı onayı gerektirir. Prototip sonrasında ilk test, kendi başsız veya etkileşimli Blender sürecinde sentetik sahne, onaylı tek okuma, sekme değişimi, yeniden eşleştirme, eski yetki reddi ve iptal senaryolarıyla yapılır. Modelleme, dosya ve viewport yetkileri kendi onay kapsamlarına tabidir.

Çalışma sonucu, bu tasarımın Çalışma görünümü için bir sonraki onaylı sentetik pilota temel olmasını sağlar. Normal Sohbet için yerleşik tarayıcının kaynak bağlamını ve Site Tools desteğini hedef hesapta doğrulamak gerekir. OpenAI, Site Tools kullanımını yerleşik tarayıcıya bağlar. Bu nedenle istemcinin hata metnindeki uzantı önerisi bu deneyde Site Tools kabul yolu olarak kullanılmadı. [OpenAI yerleşik tarayıcı kılavuzu](https://help.openai.com/en/articles/20001277-using-the-built-in-browser-in-the-chatgpt-desktop-app) · [OpenAI Site Tools sınırları](https://learn.chatgpt.com/docs/webmcp#limitations)

## Remote MCP seçeneği

OpenAI, özel MCP için erişilebilir HTTPS Streamable HTTP veya Secure MCP Tunnel belgeliyor. HTTPS yaklaşımı uzaktan erişilen bir hizmet ve ayrı kimlik doğrulaması gerektirir. Secure MCP Tunnel yerel stdio veya HTTP'ye erişen bir istemciyle dışarıya HTTPS kurar. OpenAI Platform tünel kaydı, çalışma alanı bağı, yetki ve runtime anahtarı gerektirir. Bu proje için iki yol, hedef çalışma alanının özel MCP izni ve hangi verinin uzaktan işlenebileceği doğrulandıktan sonra ayrı onay noktasına alınır. [ChatGPT bağlantı kılavuzu](https://developers.openai.com/plugins/deploy/connect-chatgpt) · [Çalışma alanı koşulları](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) · [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)

Windows terminalinde OpenAI'ın herkese açık Docs MCP uç noktasıyla gerçek Streamable HTTP `initialize` (200, protokol 2025-11-25), `notifications/initialized`, `tools/list` (beş araç) ve yalnızca genel WebMCP belgelerini arayan `search_openai_docs` çağrısı geçti. Adam'ın belgelenmiş `/mcp` adresi kimliksiz `initialize` isteğine HTTP 401 verdi. Bu iki ölçüm uzak taşıma ve Adam kimlik sınırı içindir. Blender Connector için uzak dağıtım, tünel ve ChatGPT bağlantısı ayrı onay ve gerçek uçtan uca test gerektirir. [OpenAI Docs MCP](https://learn.chatgpt.com/learn/docs-mcp) · [Adam OAuth bağlantısı](https://docs.adam.new/mcp/connect)

## Tekrar ve geri dönüş

Windows depo kökünde:

```powershell
python -m compileall -q 10_WebMCP_Probe 05_Tests
node --check 10_WebMCP_Probe/probe.js
python -m unittest discover -s 05_Tests
python 10_WebMCP_Probe/server.py --port 8765
```

PATH üzerinde çalışan Python yoksa kurulu Blender'ın `python/bin/python.exe` yürütülebilirini kullan. Yerleşik tarayıcıda adresi doğrudan yaz ve **Site araçları** altında `connector_ping` öğesini ara. Tarayıcı tam görünümdeyse **Ctrl+Shift+B** ile bölünmüş görünüme dön. Uygulamanın sohbet panelinden Çalışma'da `BC-05H-WORK`, Sohbet'te `BC-05H-CHAT` için çağrı iste. Sayfadaki son çağrı ve işlem kimliğini kontrol et. Sayfa içi test düğmesi `BC-05H-BROWSER` kullanır. [OpenAI Site Tools kullanımı](https://help.openai.com/en/articles/20001423-using-site-tools-in-the-chatgpt-desktop-app) · [OpenAI bölünmüş görünüm kılavuzu](https://learn.chatgpt.com/docs/browser#arrange-tabs-and-chat)

Mevcut Blender bağlantısının ayrı çapraz kontrolünde `CONNECTOR_TEST_PYTHON` değişkenine kurulu Python'un tam yolu verildi ve `blender --background --factory-startup --python-exit-code 1 --python 05_Tests/blender_runtime_smoke.py -- --expect-version 5.3` çalıştırıldı.

Test sonunda sunucu durduruldu ve `127.0.0.1:8765` dinleyicisinin kapandığı doğrulandı. Geri dönüş için sunucu terminalinde Ctrl+C, ardından prototip sekmelerini kapat ve birleştirmeden referans dala dön. Yerel oturum ve son çağrı bilgisi sayfa belleğindedir.
