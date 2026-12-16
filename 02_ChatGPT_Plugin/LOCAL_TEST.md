# BC-TEST-007 — Mevcut yerel kaynağın görünürlüğü

**KULLANICI KONTROLÜ GEREKLİ**

1. Windows İndirilenler klasöründeki hazır `BlenderConnector_Windows_Local_Test_BC006` klasörünü bul. Katalog dosyası bu klasörde `.agents/plugins/marketplace.json` konumunda.
2. ChatGPT Desktop menüsünde **ChatGPT** görünümünü aç. Ayrı Chat ve Work seçenekleri varsa **Work** seç. Birleşik görünümde mevcut ChatGPT ekranında kal. Yerel klasör açma seçeneği görünüyorsa BC006 klasörünü aç. [ChatGPT masaüstü kılavuzu](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)
3. **Plugins / Eklentiler** dizininde **Blender Connector Local Test** kaynağını ve **Blender Connector Probe Windows v0.0.3** girdisini ara. Yerel klasör seçeneği veya kaynak görünmüyorsa o adımda dur ve Desktop sürümüyle birlikte gördüğün seçenekleri bildir. Yeniden kurma, global ayarları değiştirme, izin genişletme veya güvenlik uyarısını geçme. [Yerel katalog kılavuzu](https://developers.openai.com/plugins/build/plugins)

Kaynak görünüyorsa ve eklenti zaten etkinse yeni yerel oturumda o kaynağı seç. Şu sentetik isteği kullan.

> connector_ping aracını challenge değeri BC-TEST-007 ile gerçekten çağır. Araç yoksa çalıştırılmadığını belirt.

Araç kartı ve gerçek araç yanıtında status ok, aynı challenge, Windows, probe_version 0.0.3 ve blender_connected false beklenir. Modelin ürettiği örnek JSON kanıt sayılmaz. İstemci hata verirse oluştuğu adımı ve hassas kısımları temizlenmiş hata kodunu kaydet. Anahtar, kişisel dosya yolu, hesap kimliği, sahne veya firma verisi paylaşma.

Work sonucu yalnızca o bağlamı doğrular. Normal Chat için T00-01 ayrı kalır. Blender'ı veya Desktop tanı servisini başlatmak gerekmez. Kaynak bulunmazsa önce resmî destekle hedef istemci ve çalışma alanı politikasını doğrula. Yeni ZIP kurmak bu kontrolün parçası değil.

Windows terminalinden paketi bağımsız olarak doğrulamak için depo kökünde şu komutu çalıştır. Yalnızca önceden doğruladığın yerel paket klasörünü ver.

```powershell
python 05_Tests/windows_probe_binary.py --catalog "$env:USERPROFILE/Downloads/BlenderConnector_Windows_Local_Test_BC006"
```

`PROBE_CATALOG_OK`, `PROBE_PROCESS_OK`, `PROBE_INITIALIZE_OK`, `PROBE_TOOLS_LIST_OK` ve `FROZEN_PROBE_OK` Windows paketinin yerel ön kontrolünü doğrular. ChatGPT Desktop için yukarıdaki araç kartı gerekir. [Windows sonuç kaydı](../07_Reports/BC-TEST-007_RESULT.md)

Önceki v0.0.2 prosedürü [geçmişte](https://github.com/kavakfatih/Blender-Connector/blob/b379c1a384330d3425af65a395f19b2f4a25eee4/02_ChatGPT_Plugin/LOCAL_TEST.md) korunuyor.
