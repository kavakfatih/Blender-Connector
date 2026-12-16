# FAZ 05 — Windows MCP araç keşfi

16 Aralık 2026 · Başlangıç `phase-05-windows-probe` / `b379c1a384330d3425af65a395f19b2f4a25eee4`.
Çalışma dalı `phase-05-mcp-diagnostics`. Normal Chat için T00-01 açık. BC-TEST-007 hedef cihazda çalıştırılmadı.

Bu satır referans commit `728baba` sırasındaki durumu kaydeder. Hedef Windows cihazındaki sonraki paket, Codex, Blender ve pilot UI kontrolleri [BC-TEST-007 sonuç kaydında](BC-TEST-007_RESULT.md). ChatGPT Desktop Çalışma görünümünde Windows Probe seçilebildi, ancak kullanıcı denemesinde araç çağrısı yapılamadı.

## Sonuç

Hedef PC'de Probe bağımsız çalışmış. ChatGPT'nin o EXE'yi başlattığını gösteren işlem kaydı, el sıkışma veya araç yanıtı yok. Boş keşif listesi, sunucunun başarılı bir `tools/list` isteğine boş liste döndürdüğünü göstermiyor. İlk eksik kanıt, aynı hesap ve sohbet bağlamında yerel kaynağın etkinliği ve istemcinin sunucuyu başlatması. Kök neden henüz kesinleşmedi.

## Geçmiş kayıtların denetimi

Uzakta 10 dal ve çalışma başlamadan önce 24 commit görüldü. Windows dalı önceki çekirdek, arayüz, eklenti, yerel entegrasyon, pilot ve MCP çalışmalarını içeriyor. macOS dalı `2a2b8b3` üzerinden ayrılmış. Ana dal `1f7dfc3`, macOS `2dcff72` olarak korundu.

| Kayıt | Denetlenen kanıt | Sınır |
|---|---|---|
| [003](BC-TEST-003.md) | v0.0.7 pilot [Windows derlemesi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49824978669) başarılı. Eklenti ve masaüstü kaynakları pilot commit'inden beri aynı. | Üç nesne ve eşleştirme kullanıcı ekran görüntüsünün raporuna dayanıyor. Orijinal görüntü depoda yok. |
| [004](BC-TEST-004.md) | [Windows ve Ubuntu işleri](https://github.com/kavakfatih/Blender-Connector/actions/runs/49829270453) başarılı. 54 test başlangıç dalında Linux'ta tekrar geçti. | Geçmiş CI günlüklerine erişim 403 verdi. İş durumları API'den, geçmiş sayılar rapordan alındı. |
| [005](BC-TEST-005.md) ve [sonuç](BC-TEST-005_RESULT.md) | İkinci PC'de eski python3 başlatıcısı çalışmamış. [EXE testi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49877106723/job/153702544780) başarılı. Sonraki commit portable komut yolunu düzeltmiş. | Kişisel paket kaydı ve UI görünürlüğü, o sohbet için kurulum veya başlatma kanıtı sağlamıyor. |
| [006](BC-TEST-006_RESULT.md) | Hedef PowerShell raporundaki sürüm, araç, challenge ve beklenen bağlantısız sonuç kaynakla tutarlı. | Kullanıcı transkriptinin raporu. Orijinal BC006 arşivi ve cihaz bu ortamda yok. |

## Yeni deneyler

- `20e1ba8` öncesinde JSON kimliği olarak `1e999` girildiğinde adaptör yanıtı serileştirirken kapanıyordu. Artık geçersiz kimlikler için -32600 ve null id döner, sonraki ping cevaplanır. Geçersiz sürüm ve hatalı initialized bildirimi oturumu ilerletmez. Hata adaptördeydi. BC006 Probe'unda bu girdinin kullanıldığına dair kanıt yok.
- `70ade637441f80d593e85a7b57f9a5d1d239154f` ile Linux x64, CPython 3.11.18, 60/60 birim ve entegrasyon testi, çekirdek self-test ve Blender 4.5.18 LTS bpy testi geçti. Başlangıç sahnesi Cube, Light ve Camera içerdi. [Windows ve Ubuntu CI](https://github.com/kavakfatih/Blender-Connector/actions/runs/49885121053) geçti.
- MCP Python SDK 1.30.0 ile stdio üzerinden 2025-11-25, initialized, liste ve gerçek çağrılar geçti. Probe tek araç, adaptör üç salt okunur araç sundu. Eşleşmesiz sahne isteği reddedildi. Başsız bpy ile sentetik Küp ölçüleri [1, 2, 3] BU okundu. Durdurma ve yeni anahtarla yeniden başlatma sonrasında eski oturumun okuması reddedildi. Fabrika sahnesi yüklenince köprü kapandı. Kullanıcı sahnesi, viewport ve ChatGPT denenmedi.
- [Windows x64 CI](https://github.com/kavakfatih/Blender-Connector/actions/runs/49885121065/job/153730894364) PyInstaller 6.16.0 ile EXE üretti. Daraltılmış PATH testi ve arşivden boşluklu dizine çıkarılan EXE ile SDK testi geçti. SDK testinde komutu test kodu çözümler. [Artifact 17040047357](https://github.com/kavakfatih/Blender-Connector/actions/runs/49885121065/artifacts/17040047357) bağımsız paketi ve tek Windows girişli yerel katalog ZIP'ini içerir. İmzasız tanı paketleri. Python ve SDK yalnızca geliştirme araçlarıdır.
- Linux Codex app-server 0.172.0-alpha.2 ile doğrudan tanımlanan adaptörün üç aracı bulundu ve ping çalıştı. Geçici yerel katalogda Windows manifestleri ve EXE yerinde Linux Python kaynağıyla kayıt ve ping geçti. İlk denemede istemci kapatma beklemesi aşıldı, test süreci açıkça sonlandırılarak tekrarlandı. 0.178.0 ile üretilen katalog da Linux'ta aynı kaynak ikamesiyle geçti. Model çağrısı yapılmadı.

- Ek Linux deneyi (`79cf73fd107a0e8748b08d5627b4ef1cb54c5de2`). Temiz bpy 4.5.18 sahnesinde Synthetic isimli tek küp oluşturuldu. Geçici Codex app-server 0.172.0-alpha.2 profilinde yalnız adaptör tanımlandı. Anahtar yalnızca alt süreç belleğine boru ve ortam değişkeniyle aktarıldı. Ephemeral thread üzerinden mcpServerStatus/list üç araç gösterdi, mcpServer/tool/call ile blender_scene_info tek MESH ve [2, 2, 2] BU döndürdü. Model çağrısı, ChatGPT veya kullanıcı oturumu kullanılmadı.
- Windows katalog testi ilk iki denemede başarısız oldu. [İkinci işin](https://github.com/kavakfatih/Blender-Connector/actions/runs/49886008935/job/153734040814) güvenli tanı bildirimleri tek sunucu, bir araç, keşif hatası olmadığını ve çağrı aşamasına ulaşıldığını gösterdi. Hata geçici profil temizliğinde PermissionError idi. Test artık stdio kapandıktan sonra süreç çıkışını bekliyor ve geçici dosya kilidinde sınırlı süre yeniden deniyor. Kalıcı hata testi başarısız kılar.

- [Windows x64 katalog testi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49886437805/job/153735544162) `79cf73f` üzerinde geçti. Codex CLI 0.178.0 geçici yerel profilde paketi buldu, yükledi ve başlattı. Tek sunucu ve tek araç bulundu. Gerçek EXE, BC-CATALOG isteğine Windows, sürüm 0.0.3, bağlantı false ve aynı challenge ile yanıt verdi. CI bildirimi `CODEX_LOCAL_CATALOG_OK Windows`. Profil temizliği de geçti. [Bu çalışmanın arşivi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49886437805/artifacts/17039024025) için GitHub dış artifact SHA-256 değeri `dadbae30e3c6d19206c5a4a321ae61a42c286868b4ac073a5c11c7ae2c96376d`. BC006 ile ikili eşitlik veya ChatGPT Desktop desteği sonucu çıkarılamaz.

## Keşif nerede kesilebilir?

1. Kaynak seçimi. Depo kökündeki katalog yalnızca eski v0.0.2 Python Probe'una gider. Standalone ZIP kendi başına katalog içermez. Yeni Local ZIP kendi kökünde yalnızca v0.0.3 EXE girişini taşır. BC006 içeriğinin aynılığı varsayılmadı. Eski kaynak ve kişisel eklentiler değiştirilmedi.
2. Kayıt ve izin. Hedef istemci sürümü, Chat veya Work bağlamı, yerel yürütme ve çalışma alanı politikası aynı oturumda kontrol edilmeli. Önceki UI ile ayrı not_installed sorgusunun farkı açıklanmadı. Plan kısıtı veya yönetici engeli kanıtlanmadı.
3. Başlatma. Her iki Probe için plugin.json ve mcp.json [Agent Plugins 1.0.0 şemalarına](https://github.com/agentplugins/agent-plugins-spec/tree/3d00b03add3144cf21697ece5b233cb2af41d886/schemas/1.0.0) göre jsonschema 4.26.0 kontrolünden geçti. [OpenAI Codex ayrıştırıcısı](https://github.com/openai/codex/blob/3592297eaa983c9677fb738a2a804b10612aa2f8/codex-rs/codex-mcp/src/agent_plugin_config.rs) paket içi ./ komutunu ve PLUGIN_ROOT çalışma dizinini çözüyor. ChatGPT Desktop'ta aynı davranış kanıtlanmadı. İmzasız EXE uyarısı varsa dur.
4. Protokol. [MCP yaşam döngüsü](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/f6120005eec1d8ed89f09d343434b6073564286b/docs/specification/2025-11-25/basic/lifecycle.mdx) uyarınca önce initialize, sonra initialized ve tools/list beklenir. Probe basit ve toleranslıdır. Adaptör hazır bildirimi bekler. Araç listesi için Blender, eşleştirme anahtarı veya Desktop tanı hizmeti gerekmez.
5. Veri erişimi. Probe hiçbir sahneye erişmez. Adaptör bugün yalnızca güvenilen yerel başlatıcıdan geçici ortam değişkeni alabiliyor. Otomatik Desktop aktarımı yok. Üretimde tek oturuma bağlı, süreli, salt okunur ve kullanıcı onaylı işletim sistemi IPC aktarımı ayrıca tasarlanmalı. Token manifest, sohbet, komut satırı veya günlükte tutulmamalı. Görsel ve değişiklik izinleri ayrılmalı.

## Resmî kaynaklar ve seçenekler

[OpenAI eklenti örnekleri](https://github.com/openai/plugins/tree/b81fd9eb0c96f5cfa06cab4479560bdec4c52592) yerel Codex katalog düzenini gösteriyor. [OpenAI Apps SDK örnekleri](https://github.com/openai/openai-apps-sdk-examples/tree/18cc38e78a968712c357bacdc3c79fead5bfc6b4#testing-in-chatgpt) ChatGPT için erişilebilir URL ile ayrı bir bağlantı yolu gösteriyor. Buluttaki süreç kullanıcının bilgisayarındaki loopback adresine ulaşamaz. Yeni bir uzak servis, tünel veya yetki değişikliği uygulanmadı. Uzak mimari ayrı güvenlik ve kullanıcı onayı gerektirir.

Bu oturumda [Desktop](https://developers.openai.com/plugins/deploy/desktop-only), [eklenti oluşturma](https://developers.openai.com/plugins/build/plugins), [ChatGPT bağlantısı](https://developers.openai.com/plugins/deploy/connect-chatgpt), [hesap desteği](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) ve [Work](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) sayfalarına ağ politikası nedeniyle erişilemedi (403). Önceki raporlardaki üyelik ve yayımlama koşulları yeniden doğrulanamadı. Normal Chat için yerel stdio desteği varsayılmıyor.

## Tekrar ve geri dönüş

Depo kökünde ayrı bir Python 3.11 test ortamı kullan. SDK (MIT) yalnızca test içindir. Blender testi temiz bir Python sürecinde sentetik sahne oluşturur. Açık Blender projesinde çalıştırma.

```bash
python -m unittest discover -s 05_Tests -v
(cd 09_Connector_Desktop && python -m core --self-test)
python -m pip install mcp==1.30.0 bpy==4.5.18 numpy==1.26.4
CONNECTOR_TEST_PYTHON="$(command -v python)" python 05_Tests/blender_runtime_smoke.py
python 05_Tests/mcp_sdk_smoke.py --blender
```

Windows CI komutları [iş akışında](../.github/workflows/windows-probe.yml). Codex CLI 0.178.0 (Apache-2.0) yalnızca katalog testi için geçici profilde çalışır. Tanı arşivleri ürün dağıtımı değildir. Geri almak için çalışma dalını birleştirmeden bırak ve başlangıç dalına dön. Kullanıcı makinesine kurulum yapılmadı.

Sonraki adım [BC-TEST-007](../02_ChatGPT_Plugin/LOCAL_TEST.md). Gerçek normal Chat çağrısı ve sentetik veri paylaşımı onayı öncesinde modelleme veya viewport aşamasına geçilmez.
