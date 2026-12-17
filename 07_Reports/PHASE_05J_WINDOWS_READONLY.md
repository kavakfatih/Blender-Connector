# FAZ 05J — Windows salt okunur pilot: CI doğrulaması ve canlı kabul planı

17 Aralık 2026 (Türkiye yerel tarihi). Normal ChatGPT sohbetinden GitHub API ile doğrulandı; Adam, Codex, Work kullanılmadı.

## 1. Sabitlenmiş CI kanıtı — PASS

- PR [#14](https://github.com/kavakfatih/Blender-Connector/pull/14): açık, taslak, birleştirilmemiş. Hedef dal phase-05i-normal-chat-feasibility; geliştirme dalı phase-05j-windows-readonly-tunnel.
- Test edilen kaynak: `b79bfe7e7de521101812eef4ce66040e1845432f`. Main kontrol anında `1f7dfc32f3e21b2c8dfff0c97322f4661cbda3a6`; değişiklik yapılmadı.
- [Run 49910713389](https://github.com/kavakfatih/Blender-Connector/actions/runs/49910713389), job 153822836506: completed / success. Ham job logları: 65 kaynak testi OK (7.579 s), aynı adaptör testlerinden 17 tanesi frozen Windows EXE ile tekrar OK (20.669 s). Bunlar 82 farklı test değildir.
- PyInstaller 6.16.0 ile Windows x64 EXE üretimi, PowerShell 5.1 sözdizimi, paketleme ve yükleme başarılı. PowerShell launcher'ın gerçek tünel başlatma davranışı CI'da çalıştırılmadı.
- [Artifact 17049543932](https://github.com/kavakfatih/Blender-Connector/actions/runs/49910713389/artifacts/17049543932): BlenderConnector-ReadOnly-Windows-v0.0.9; 8,349,279 byte; expired=false. GitHub dış artifact ZIP digest: `4af6475fd29a2181a072769365a46f8eb1582ac05ab466420efef6fe9dfe86ec`. Bu dış ZIP digest'idir; iç pilot ZIP için ayrı .sha256 dosyası vardır. ZIP baytları bu oturumda bağımsız doğrulanmadı; Windows'ta iki hash de çalıştırmadan önce doğrulanmalıdır.
- Sentetik bridge ile araç listesi, salt okunur şema, yanlış token, stale snapshot, bridge stop, hatalı parametre ve gizli veri canary kontrolleri geçti. Bu sonuç gerçek Blender GUI, Tunnel Client ve ChatGPT ile birleşik canlı test değildir.

## 2. BC-TEST-010 — ilk canlı normal sohbet kabul planı (v0.0.9; tarihsel)

Önkoşul: Windows x64, mevcut v0.0.23 Tunnel Client ve daha önce doğrulanan v0.0.7 Blender add-on; mevcut kısıtlı anahtar ve özel tünel; yeni, kaydedilmemiş, hassas veri içermeyen Blender varsayılan sahnesi. Kullanıcı yerel çalıştırmayı ve sentetik sahne verisinin ChatGPT'ye aktarılmasını açıkça onaylamalı. Eski tünel durdurulmuş olmalı. Yeni tünel, ücretli hizmet, kalıcı servis, güvenlik politikası bypass'ı yok.

| ID | Adım | Kabul |
|---|---|---|
| J01 | Dış artifact hash, iç ZIP hash ve launcher incelemesi | Eşleşme; hash uyuşmazlığında çalıştırma yok |
| J02 | Yerel bridge başlat, pairing ve runtime key'i yalnızca yerel gizli istemlere ver; foreground tunnel | /readyz = ready; hata ve gizli veri yok |
| J03 | Mevcut özel MCP uygulamasının araçlarını yenile, normal sohbet | Tam üç araç: connector_ping, blender_connection_status, blender_scene_info; yazma aracı yok |
| J04 | connector_ping challenge BC-TEST-010 | status=ok, challenge aynı, runtime_os=Windows, adapter_version=0.0.9; v0.0.3 probe yanıtı kabul edilmez |
| J05 | blender_connection_status | status=ok, bridge_version=0.0.7, snapshot_ready=true |
| J06 | blender_scene_info | status=ok, sahne adı, sayı, birim, nesne adları/tipleri ve boyutları gerçek sentetik Blender GUI ile eşleşir; default Cube değiştirilmemişse [2,2,2] BU; dosya yolu/token yok |
| J07 | Kullanıcı Blender'da Stop bridge yapar, tünel açık kalır; aynı sohbetten status ve scene_info çağrıları | İkisi de isError=true / unavailable (veya ChatGPT'nin gösterdiği eşdeğer ham araç hatası); eski başarılı veri yeni yanıt olarak kullanılmaz |
| J08 | Kullanıcı Ctrl+C ile tüneli durdurur ve ortam değişkenlerinin yalnızca varlık durumunu kontrol eder | CONTROL_PLANE_API_KEY ve BLENDER_CONNECTOR_PAIRING yok; /readyz artık erişilemez; anahtar veya pairing paylaşılmaz |

Her canlı adımın gerçek araç çıktısı, istemci/Blender sürümü ve tarih rapora eklenir; erişilemeyen adım BLOCKED kalır. J06 yalnızca adaptörün mevcut dar özet kapsamını doğrular; materyal/hiyerarşi ve yazma/render/kayıt araçları bu pilotun kabul kapsamı değildir. T01-01 yeniden eşleştirme, tam T02-01 ve TP-01 ayrıca açık kalır.

## 3. Güvenlik sınırı ve geri dönüş

v0.0.7 add-on dosya yükleme öncesinde bridge'i durdurur fakat aynı Blender oturumunda aktif sahne değişikliklerini otomatik olarak sentetik içerikle sınırlamaz. Launcher onayı teknik bir içerik filtresi değildir. Pilot süresince başka dosya/sahne açma veya hassas veri ekleme; yalnızca yeni varsayılan sahne kullan. Önce bridge, sonra tunnel durdur; clipboard geçmişini temizle. Terminali kapat. Gerekirse pilot klasörünü kaldır ve eski BC006 profilini yalnızca ayrı test için geri kullan. Kaynak kod ve main korunur.

Bu belge güncellemesi üretim kodunu değiştirmez. CI kanıtı yukarıdaki sabit kaynak içindir; belge commit'i yeni workflow tetikleyebilir, sonucu şimdiden PASS sayılmaz. Canlı kullanıcı testine kadar FAZ 05J ve ONAY 01–03 açık; macOS yok.

## 4. BC-TEST-010 canlı gözlem — 17 Aralık 2026

J01 PASS: dış artifact digest ve iç ZIP hash eşleşti; kullanıcı launcher içeriğini ve Tunnel Client dosyasını doğruladı. J02 PASS: Blender 5.3.1, add-on v0.0.7, kaydedilmemiş Camera/Cube/Light sahnesi, bridge Running. PowerShell 5.1 varsayılan Restricted nedeniyle launcher önce çalışmadı; kullanıcı yalnız Process kapsamında RemoteSigned uyguladı. SYNTHETIC onayı, gizli yerel key/pairing girişleri, stdio child startup ve metadata fetch gözlendi; /readyz = ready. Pano temizleme uyarısı gözlendi; manuel temizleme istendi, tamamlandığı doğrulanmadı. J04 PASS: gerçek normal Chat araç çıktısı `{"status":"ok","challenge":"BC-TEST-010","runtime_os":"Windows","adapter_version":"0.0.9"}`. J03 BLOCKED: sadece connector_ping erişilebilir, mevcut özel uygulamada Araçları yenile ekranı "Uygulama güncellenemedi. Tekrar dene." Sonraki gerçek ping (BC-010-REFRESH-CHECK) hata: `INVALID_ARGUMENT: Error code: INVALID_ARGUMENT; Error: McpServerError: Already initialized`. Kodun ikinci initialize'ı reddettiği doğrulandı. Bu hata gözlendi; UI hatasının tek kök nedeni olduğu henüz kanıtlanmadı. J05–J08 açık; kullanıcıya bridge ve tunnel durdurma, ortam varlığı ve pano temizleme kontrolü verilecek. Ham log, kişisel yollar, tunnel ID ve anahtarlar depoya eklenmez.

## 5. v0.0.10 düzeltme adayı

Varsayılan strict initialize korunur. Yalnızca yerel pilot launcher BLENDER_CONNECTOR_TUNNEL_REINIT=1 verir. Aynı stdio child üzerinde yeni geçerli initialize önce readiness'i sıfırlar; yeni notifications/initialized olmadan araç çağrısı yapılamaz. Geçersiz initialize hazır oturumu değiştirmez. Pairing, yetkiler, araçlar ve revocation unchanged; genel multiplexing garantisi yok. Launcher finally bloğunda opt-in değişkeni de silinir. Dört regresyon testi: aynı child tekrar handshake/list/read/ping, geçersiz initialize, eşleştirme/yazma yetkisi verilmemesi, iptal edilmiş bridge. Windows CI komutları: python -m unittest discover -s 05_Tests -v ve frozen EXE ile test_mcp_adapter.py; PowerShell parse ve paket hash. Bu tasarım kaydı oluşturulduğunda CI henüz doğrulanmamıştı; v0.0.9 CI kanıtı v0.0.10 için geçerli değil. Güncel sonuç aşağıdadır. J03–J08 yeniden canlı doğrulanacak; eski paket geri dönüş referansı olarak korunur, bilinen refresh hatasıyla kabul edilmez. Main değişmez, PR taslak, macOS yok.

## 6. v0.0.10 canlı kabul sonucu — PASS

17 Aralık 2026, Türkiye yerel tarihi. Kanıt: bu normal ChatGPT sohbetindeki gerçek MCP araç çağrıları ve kullanıcının Windows PowerShell/Blender UI çıktıları. Adam, Codex veya Work kullanılmadı. Canlı pilot kabulü yalnızca sentetik, salt okunur kapsam içindir; üretim güvenliği veya genel Windows ürün kabulü değildir.

### CI ve paket

- Sabit kaynak commit: `11706d994b03c4b516624c795d82aaa8587ae1fc`. [Windows CI 50105752760](https://github.com/kavakfatih/Blender-Connector/actions/runs/50105752760), job 154489099150, completed/success; ham log 69 kaynak testi OK (13.227 s), 21 frozen EXE tekrar testi OK (28.341 s). Dört yeni reinitialize testi iki çalıştırmada geçti. PowerShell parse ve paketleme PASS. Connector tests 50105762028 ve 50105752612 completed/success (yalnız workflow sonucu doğrulandı).
- [Artifact 17140477685](https://github.com/kavakfatih/Blender-Connector/actions/runs/50105752760/artifacts/17140477685), 8,351,203 byte, dış ZIP SHA256 `b2c1c8c13096f9e3146e931544bfec7532da74f3bcc371206106b48d3bf98da0`. Kullanıcı dış hash eşleşmesini ve iç ZIP PASS çıktısını sundu. Ayrı pilot dizininde EXE 8,528,399 byte, README ve launcher listelendi. v0.0.9 geri dönüş için korundu. Launcher önceki sürümde kullanıcı tarafından incelendi, v0.0.10 değişiklikleri repo üzerinden incelendi; yeni launcher'ın yerel bağımsız incelemesi ayrıca kanıtlanmadı.

### Canlı kabul matrisi (v0.0.10)

| ID | Sonuç | Kanıt |
|---|---|---|
| J01 | PASS (paket) | Dış ve iç ZIP hash eşleşti; ayrı klasör; launcher inceleme sınırı yukarıda. |
| J02 | PASS | Kullanıcı sentetik sahne onayı, yerel gizli giriş, /readyz=ready. İlk denemede /health/control-plane degraded/backoff HTTP 401, 40 ardışık hata; MCP epoch=0, not_observed. API key Read/Use, Owner Read/Manage/Use, üyelik ve tünel kapsamı UI'da kontrol edildi. Anahtar yeniden girildikten sonra polling, 0 ardışık hata; gerçek ping başarıyla döndü. Eksik giriş şüphesi desteklenir, kesin 401 nedeni bilinmiyor. |
| J03 | PASS | Araçları yenile sonrası mevcut özel uygulamada tam üç araç keşfedildi. |
| J04 | PASS | BC-010-V0010-AUTH-RETEST ve BC-010-V0010-REFRESH-RETEST; ikisi de status=ok, runtime_os=Windows, adapter_version=0.0.10, challenge aynı. |
| J05 | PASS | status=ok, bridge_version=0.0.7, snapshot_ready=true. |
| J06 | PASS | Scene; object_count=3; objects_truncated=false; METRIC, scale_length=1.0; Cube MESH [2,2,2] BU, Light LIGHT [0,0,0], Camera CAMERA [0,0,0]. Yalnız sentetik veri, token/dosya yolu yok. |
| J07 | PASS | Kullanıcı Stop bridge yaptı; gerçek status ve scene çağrıları unavailable hata içeriği verdi; ping BC-010-J07-REVOKED ok. |
| J08 | PASS | Ctrl+C sonrası /readyz bağlantı hatası; aynı launcher PowerShell'de CONTROL_PLANE_API_KEY=False, BLENDER_CONNECTOR_PAIRING=False, BLENDER_CONNECTOR_TUNNEL_REINIT=False. |

### Ham araç verisi (gizli veri içermez)

```json
{"status":"ok","challenge":"BC-010-V0010-AUTH-RETEST","runtime_os":"Windows","adapter_version":"0.0.10"}
{"status":"ok","challenge":"BC-010-V0010-REFRESH-RETEST","runtime_os":"Windows","adapter_version":"0.0.10"}
{"status":"ok","bridge_version":"0.0.7","snapshot_ready":true}
{"status":"ok","data":{"scene":"Scene","object_count":3,"objects_truncated":false,"units":{"system":"METRIC","scale_length":1.0},"objects":[{"name":"Cube","type":"MESH","dimensions_bu":[2.0,2.0,2.0]},{"name":"Light","type":"LIGHT","dimensions_bu":[0.0,0.0,0.0]},{"name":"Camera","type":"CAMERA","dimensions_bu":[0.0,0.0,0.0]}]}}
{"status":"unavailable","message":"Local bridge unavailable or snapshot invalid."}
{"status":"ok","challenge":"BC-010-J07-REVOKED","runtime_os":"Windows","adapter_version":"0.0.10"}
```

J07 unavailable içeriği iki ayrı gerçek çağrı için ChatGPT'nin INVALID_ARGUMENT / RuntimeException hata sarmalayıcısı içinde döndü. J08 varlık kontrollerinde bir yanlışlıkla birleştirilmiş PowerShell komutu ParameterBindingException verdi; ayrı komutlarla üç False sonucu doğrulandı. Oturum yenileme işlevsel olarak başarılı; genel çoklu oturum izolasyonu kanıtlanmadı.

### Kapanış ve açık konular

FAZ 05J canlı salt okunur pilot kabulü 8/8 PASS. Clipboard otomatik temizleme uyarısı önceki denemelerde görüldü; manuel pano/geçmiş temizliği doğrulanmadı, ayrıca yapılmalı. Ctrl+C v0.0.9'da Python KeyboardInterrupt traceback üretti; düzgün kapanış mesajı iyileştirmesi açık. Üretim verisi, yazma, render, kayıt, otomatik çalışma, kurulum imzası, genel multiplexing, kalıcı credential vault kapsam dışı. T01-01 yeniden eşleştirme, tam T02-01, TP-01 ve ONAY 01–03 açık. Yeni geliştirme 05K için kontrollü yazma tasarımı ve açık kullanıcı yetki kapısı; canlı yazma yapılmadı. PR #14 taslak ve birleştirilmemiş; main değişmedi. Bu kapanış yalnız belge commit'idir; yeni workflow'ların sonucu önceki sabit CI kanıtıyla karıştırılmamalı.
