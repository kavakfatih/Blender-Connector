# BC-TEST-007 — Windows yerel MCP teşhisi

16 Aralık 2026 · Windows · Taban `728baba` · Çalışma dalı `phase-05-windows-bc-test-007`

**BC-TEST-007 engelli.** ChatGPT Desktop Çalışma görünümünde Windows Probe seçilebildi. Yalnızca Windows Probe ile yapılan kullanıcı denemesinde `connector_ping` kullanılamadı ve araç kartı oluşmadı. Paketin yerel Windows yürütümü ve Codex çağrısı geçti. ChatGPT Desktop'ın EXE'yi başlatıp başlatmadığı ve boş araç keşfinin kök nedeni açık. Normal Chat için T00-01 ve FAZ 05 açık.

| Katman | Gözlenen sonuç |
|---|---|
| Python ve mock testleri | Blender ile gelen CPython 3.13.13, `compileall` ve 61/61 test geçti. Yeni arşiv testi geçerli katalog yolunu kabul ediyor ve değiştirilmiş yolu çalıştırmadan reddediyor. |
| Hedef Windows'ta mevcut BC006 | Katalog doğru eklenti köküne ve v0.0.3 EXE'sine çözümlendi. İki MCP manifesti aynı stdio başlatıcısını içeriyor. EXE daraltılmış PATH ile çıktı, 2025-11-25 üzerinde uzlaştı, tek salt okunur aracı listeledi ve `BC-TEST-007-STDIO` değerini Windows/v0.0.3/bağlantısız yanıtıyla geri verdi. Tanımlanmamış araç reddedildi. |
| Windows paketleme | Mevcut BC006 EXE'si ile bağımsız ve yerel katalog ZIP'leri, SHA-256 yan dosyaları ve arşiv doğrulaması üretildi. Boşluklu klasöre açılan katalog aynı stdio kontrolünden geçti. Windows CI, PyInstaller 6.16.0 ile yeni EXE üretti. Yeni EXE bağımsız stdio, çıkarılmış katalog, MCP SDK ve izole Codex 0.178.0 katalog testlerinden geçti. [Windows CI işi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49891120495/job/153752109568) · [CI arşivi](https://github.com/kavakfatih/Blender-Connector/actions/runs/49891120495/artifacts/17040944547) |
| Codex oturumu | Var olan araç `connector_ping` ile `BC-TEST-007-CODEX` değerini geri verdi. Sonuç Windows, v0.0.3 ve `blender_connected: false` içerdi. Bu çağrı mevcut Codex oturumuna ait. |
| Başsız gerçek Blender | Yeni fabrika sürecinde Blender 5.3.1, varsayılan Cube/Light/Camera sahnesini köprü üzerinden okudu. Masaüstü istemcisi ve stdio MCP adaptörü sahne, birim, nesne türü ve boyut alanlarında eşleşti. Köprü durduruldu. Varsayılan kabul hedefi 4.5 olarak kaldı. Bu cihazda 5.3 keşif testi yapıldı. |
| Gerçek Windows arayüzü | Mevcut v0.0.7 pilot EXE'si `--self-test` ile sıfır çıkış kodu verdi. Computer Use ile pilot penceresi açıldı, hizmet `Stopped → Running → Stopped` olarak görüldü ve test penceresi kapandı. ChatGPT satırı `Not integrated` gösterdi. Bu görsel testte Blender eşleştirmesi yapılmadı. |
| ChatGPT Desktop | Çalışan ChatGPT süreçleri `OpenAI.Codex` Windows paket sürümü `26.1212.5555.0` (x64) ile eşleştirildi. Kullanıcı ekran görüntüsünde Çalışma görünümü, yerel klasör ve **Blender Connector Probe Windows** seçimi görüldü. Kullanıcı katalog adının seçicide görünmediğini ve sonraki yalnızca Windows Probe denemesinde `challenge=BC-TEST-007` için aracın oturumda kullanılamadığını bildirdi. Araçtan hata veya yanıt dönmedi. Katalog kaynağı, başlatılan EXE ve MCP el sıkışması doğrulanamadı. Computer Use becerisi Desktop arayüzünün otomasyonuna izin vermiyor. |

İlk başsız çalıştırma mevcut 5.3.1 kurulumunda testin 4.5 sürüm denetimine takıldı. Sürüm beklentisi açık bir parametre oldu. MCP ile masaüstünün ilk karşılaştırması masaüstünün daha geniş veri kümesi nedeniyle başarısız oldu. Tekrar testinde MCP'nin izin verilen özeti doğrulandı. Kullanıcının açık Blender oturumu ve sahne dosyaları test dışında kaldı.

İlk Windows CI birim testi geçici dizinin kısa NTFS yolunu (`RUNNER~1`) uzun, çözümlenmiş yolla karşılaştırdı. Test artık beklenen ve gerçek yolları aynı biçimde çözümlüyor. Windows Python 3.11 CI tekrarında 61 test, çekirdek öz sınaması ve temiz Probe derlemesi geçti. [İlk Windows CI sonucu](https://github.com/kavakfatih/Blender-Connector/actions/runs/49891120360/job/153752110401) · [Birim test tekrarı](https://github.com/kavakfatih/Blender-Connector/actions/runs/49891648446/job/153753918484) · [Paketleme tekrarı](https://github.com/kavakfatih/Blender-Connector/actions/runs/49891648653/job/153753919800)

OpenAI, yerel stdio eklentilerinin Desktop ve yerel sohbet gerektirdiğini, yayımlama başvurularının ise onaylı iş ortaklarıyla sınırlı olduğunu belgeliyor. Yerel katalog görünürlüğü istemciye göre değişebilir. Bu yayımlama şartı, bu hesaptaki katalog sorununun nedeni olarak doğrulanmadı. [Desktop-only](https://developers.openai.com/plugins/deploy/desktop-only) · [Katalog paketleme](https://developers.openai.com/plugins/build/plugins) · [Work ve istemci koşulları](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)

ChatGPT'ye doğrudan özel MCP sunucusu eklemek için belgelenen yollar HTTPS ve Secure MCP Tunnel. Bu yollar ayrı taşıma ve hesap koşullarına tabi. Mevcut çalışmada yerel stdio paketi sınandı. [ChatGPT MCP bağlantı kılavuzu](https://developers.openai.com/plugins/deploy/connect-chatgpt) · [Hesap ve çalışma alanı koşulları](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)

## Tekrar, geri dönüş ve sonraki adım

Depo kökünde `python` yerine gerekirse kurulu Blender'ın `python/bin/python.exe` yolunu kullan. `$env:CONNECTOR_TEST_PYTHON` aynı Python yürütülebilirinin tam yolunu alır.

```powershell
python -m compileall -q 02_ChatGPT_Plugin 03_MCP_Server 04_Blender_Addon 05_Tests 06_Installers/Windows 09_Connector_Desktop
python -m unittest discover -s 05_Tests
python 05_Tests/windows_probe_binary.py --catalog "$env:USERPROFILE/Downloads/BlenderConnector_Windows_Local_Test_BC006"
blender --background --factory-startup --python-exit-code 1 --python 05_Tests/blender_runtime_smoke.py -- --expect-version 5.3
```

Çekirdek öz sınaması için `09_Connector_Desktop` klasöründe `python -m core --self-test` çalıştır. Yerel tanı arşivleri yok sayılan `dist/bc-test-007` klasöründe. Geri dönmek için çalışma dalını birleştirmeden `phase-05-mcp-diagnostics` dalına geç.

Sonraki teşhis adımı bu paket sürümü, aynı hesap ve aynı çalışma alanında yerel Work yürütümü ile özel `stdio` eklentisinin kullanım koşullarını OpenAI desteğiyle doğrulamak. Yeniden denemede [BC-TEST-007 adımları](../02_ChatGPT_Plugin/LOCAL_TEST.md) geçerli. Normal Chat, ayrı bir gerçek araç kartı gerektirir. [ChatGPT Desktop yardım ve destek bilgisi](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)
