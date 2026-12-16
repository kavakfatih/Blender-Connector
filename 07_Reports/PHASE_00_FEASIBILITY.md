# FAZ 00 — Fizibilite (ara rapor, 2026-12-16)

## Sonuç
Kişisel yerel MCP paketi oluşturma başarılı. Gerçek ChatGPT Desktop araç çağrısı ve Blender bağlantısı henüz doğrulanmadı. FAZ 00 açık.

## Belgeler ve karar
- https://developers.openai.com/plugins/deploy/desktop-only — yerel stdio ve PLUGIN_ROOT; public gönderim ayrı onay gerektirir, yerel thread gerekir.
- https://developers.openai.com/plugins/build/plugins — portable plugin.json/mcp.json ve yerel marketplace; farklı istemci yüzeylerinde erişim değişebilir.
- https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt — web custom MCP Business/Enterprise/Edu; localhost doğrudan bağlanmaz; tünel yetki gerektirir.
- https://github.com/ahujasid/mcp-for-blender — upstream README: <=2.3.4 MIT, >=2.4.0 GPLv3+; anonim varsayılan telemetri DISABLE_TELEMETRY=true ile kapatılabilir. Upstream socket için auth/encryption riski; internet erişimi yasak. Kesin tag/commit/lisans dosyası henüz doğrulanmadı; upstream kod alınmadı.
- https://github.com/ahujasid/mcp-for-blender/blob/main/src/blender_mcp/server.py — scene, viewport PNG ve serbest kod yetenekleri. Serbest kod MVP dışında.

## Deneme
Bağımsız, stdlib tabanlı minimal MCP stdio denemesi; production MCP SDK uyumluluğu iddiası yok. connector_ping yalnızca sentetik challenge ve OS ailesi döndürür. Blender, ağ veya kullanıcı dosyası erişimi yok. python3 PATH varsayımı macOS/Linux için; Windows'ta uygun interpreter doğrulanmalı veya manifest değiştirilmeli.
Paket kişisel PRIVATE eklenti olarak oluşturuldu: https://chatgpt.com/plugins/plugins_6b229ec4f8fc8191b59eb1c09610a5fe .
Host pakete author ve uyumluluk manifestleri ekledi. Repo orijinal manifesti kişisel iletişim bilgisi olmadan korur. Kullanıcı kurulum/onayı ve gerçek araç çağrısı bekleniyor.

## Test kanıtı
İzole Linux çalışma ortamı, python -m unittest discover -s 05_Tests -v.
8 test geçti: initialize, tools/list, challenge, invalid, unknown tool, notification, unknown method, manifest. Süre 5.797 s. Resmî SDK/Inspector veya hedef ChatGPT Desktop ile protokol uyumluluğu test edilmedi.
T00-01: ENGELLİ (gerçek istemci çağrısı yok).
T00-02: KISMİ (doküman ve lisans aralığı; sabit upstream sürümü doğrulanmadı).
T01+ : Çalıştırılmadı.

## Yerel kabul
ChatGPT Desktop'ta kişisel Probe eklentisini aç/kur; yerel yürütme destekleyen yeni sohbetten eklentiyi seç. Herhangi bir Blender dosyası açmak gerekmez. Rastgele sentetik challenge ile connector_ping aracının gerçek araç çıktısını iste; OS ailesi ve challenge eşleşmeli. Blender_connected false beklenir. Araç görünmüyorsa istemci/surface ve kurulum hatasını kaydet; Codex'te başarılı olması hedef normal sohbetin kanıtı değildir.
