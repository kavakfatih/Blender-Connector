# BC-TEST-009 — PASS: normal sohbet → yerel Windows MCP

17 Aralık 2026 (Türkiye yerel tarihi). Gerçek normal ChatGPT sohbeti; Work, Codex, Adam veya WebMCP kullanılmadı.

## Kanıtlar

- Kullanıcı Windows üzerinde resmî Tunnel Client v0.0.23 (72a71696e39463b60e1b9a9eb87fe98d75c3aec1) sürümünü doğruladı, özel tüneli oluşturdu, çalışma alanını seçti ve yalnızca Tunnels Read + Use yetkileri olan Restricted runtime anahtarını oluşturdu. Anahtar sohbetle paylaşılmadı; süreli/harcama sınırlı anahtar önerildi, son değerler bağımsız olarak doğrulanmadı.
- Daha önce BC-TEST-006 ile sınanan bağımsız Windows Probe v0.0.3 EXE, sample_mcp_stdio_local profiliyle bağlandı. Doctor RESULT ok; stdio yürütülebilir dosya PASS. Başlangıç kayıtlarında stdio MCP command started, loopback health server listening, tunnel metadata fetched. Kullanıcı /readyz yanıtını ready olarak paylaştı. Araç keşfinden önce /health/mcp child_state=running, state=not_observed, initialize_epoch=0.
- Kullanıcı özel Blender Connector uygulamasını oluşturup bağladı ve tünelin açık olduğunu bildirdi. Normal sohbette gerçek connector_ping aracı keşfedildi; challenge BC-TEST-009 ile çağrıldı. Gerçek araç sonucu:

```json
{"status":"ok","challenge":"BC-TEST-009","runtime_os":"Windows","probe_version":"0.0.3","blender_connected":false}
```

## Karar ve sınırlar

**T00-01 PASS (sentetik yerel Windows araç çağrısı).** Normal sohbet için erişim önkoşulu sağlandı. Bu, bu hesap/oturum ve Windows test düzeneğine özgü kanıttır; tüm planlar, dağıtım, canlı Blender okuma/yazma veya render doğrulaması değildir. Tünel için ücretlendirme doğrulanmadı. Kullanıcı kontrollü testte yalnızca sentetik ping sunuldu. API anahtarı, tünel kimliği, kişisel dosya yolları ve ham ekran görüntüleri depoya alınmadı.

FAZ 05 ürün entegrasyonu, FAZ 05H Work alternatifi ve ONAY 01–03 açık. Sonraki adım FAZ 05J: mevcut salt okunur Blender MCP adaptörünün güvenli tünel profiliyle entegrasyonu; kullanıcı kontrollü eşleştirme ve veri erişimi onayı gerekli. İlk testten sonra tünel Ctrl+C ile durdurulmalı, PowerShell ortamındaki CONTROL_PLANE_API_KEY kaldırılmalı. Kalıcı servis, gerçek Blender erişimi ve yeni ücretli işlem başlatılmadı. Kod değişikliği yok; CI yeniden çalıştırılmadı; main birleştirilmedi. Windows kabulü öncesi macOS geliştirmesi beklemede.
