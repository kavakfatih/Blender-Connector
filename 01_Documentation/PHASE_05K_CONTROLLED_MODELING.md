# FAZ 05K.01 — Kontrollü modelleme ve yazma yetkilendirmesi (tasarım önerisi)

2026-12-17. Windows x64, normal ChatGPT, yerel Blender 5.3.1, önceki salt okunur pilot BC-TEST-010 v0.0.10 (8/8). Taban: 5a11fb2f6bcf7c7bd1f81dc1b278ea31483480d4. 05K.01 tasarım kaydı; çalışma kodu, kurulum, canlı yazma ve üretim onayı değildir. Ana yol haritasındaki ONAY 01–03 beklemektedir; 05K alt faz numarası bu onayların yerine geçmez.

## 1. Kritik ilk kapı — hedef sohbetin gerçek yazma aracı erişimi

Resmî OpenAI API rehberi (https://developers.openai.com/api/docs/guides/custom-mcp-server) özel MCP eklentilerinde yazma araçlarını ve onayları tarif eder. Help Center (https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) tam özel MCP desteğini Business ve Enterprise/Edu için listeler. Mevcut kişisel hesapta gerçek okuma başarılıdır, ancak bu durum yazma erişimini kanıtlamaz. Plan/istemci politikası aşılmayacak, araç yanlışlıkla read-only olarak işaretlenmeyecek. İlk adım ayrı geliştirme profiliyle, Blender veya dosya sistemine erişmeyen yalnız geçici sentetik bellek sayacına etki eden gerçek yazma sınıflı bir probe: kullanıcı onayı, çağrı, sayaç 0→1, okuma ile doğrulama, aynı işlem kimliği tekrarında 1 kalması. Probe süreci kapanınca veri kaybolur. Mevcut üç salt okunur araç/profil korunur; canlı probe için açık yerel onay ve test edilmiş paket gereklidir. Mevcut kişisel hesapta write tool keşfi/çağrısı engellenirse BLOCKED; plan yükseltme, Work/Codex/Adam veya başka bir yol otomatik uygulanmaz.

## 2. Güvenli mimari

Normal ChatGPT → mevcut özel Secure MCP Tunnel → tipli stdio adapter → 127.0.0.1 doğrulanmış bridge → Blender main-thread.

- Varsayılan ve geri dönüş: 05J salt okunur; eski v0.0.7 bridge POST reddetmeye devam eder. Yeni sürüm ayrı deneysel paket, ayrı açık yerel başlatma modu. İzinler keşif etiketlerinden bağımsız olarak bridge içinde zorunlu.
- Kullanıcı yerel Blender panelinden yeni, kaydedilmemiş sentetik pilot sahnesini açıkça seçer; dosya yolu boşluğu tek başına yeterli değildir. Pilot için özel olarak oluşturulan sahne ve pilot koleksiyon kimlikleri oturuma bağlanır; üretim sahnesi ve mevcut nesneler kapsam dışıdır. Dosya yükleme, sahne değişimi, kilit, süre dolumu, stop, eklenti kaldırma halinde yazma izni ve bekleyen istekler iptal edilir. Her işlem uygulanmadan hemen önce geçerli sahne, izin, nesne sahipliği ve revizyon yeniden kontrol edilir.
- İki aşama: tipli parametrelerle önizleme/plan (değişiklik yapmaz, gizli onay bilgisi döndürmez); işlemin hedefi ve ölçüleri yerel Blender panelinde gösterilir; kullanıcı tek işlem için yerel onay verir. Onay tek kullanımlı, 60 s süreli, oturum + sahne + revizyon + kanonik payload hash ile bağlıdır. MCP/ChatGPT onayı bu yerel denetimin yerine geçmez. Onay aracı uzaktan erişilebilir değildir. Bekleyen plan kaydı oluşturmak state değişimidir; write olarak işaretlenir. Hesaplanan salt okunur ölçü önizlemesi ayrı araç olabilir.
- İlk mutasyon: yalnız pilot koleksiyonuna tek yeni silindir; mevcut Cube/Camera/Light ve diğer veriler korunur. Blender API ana iş parçacığında; sabit 64 segment, mesh vertex verisi sınırlı. Genel Python, shell, keyfi bpy operator adı, dosya, ağ, dışa aktarım, silme, render ve kayıt yok. Arka plan thread bpy çağırmaz.
- Boyut sözleşmesi: mm açık parametre; yalnız METRIC ve sonlu pozitif scale_length; BU = mm / (1000 × scale_length). İlk pilot için scale_length=1.0 zorunlu. Çap ve yükseklik 1–1000 mm, konum başlangıçta [0,0,0] BU. İsim ASCII [A-Za-z0-9_-]{1,40}, mevcut isim çakışması reddedilir (sessiz .001 yok). NaN/Inf, bool, bilinmeyen anahtar, taşan değer reddedilir. Ölçüm örneği Ø100 ×20 mm → [0.1,0.1,0.02] BU. Ölçüm toleransı 0.01 mm; dünya eksenleri ile hizalı, uygulanan mesh ölçüsü doğrulanır. Tolerans ve sınırlar ilk pilot tasarım varsayımlarıdır.
- İşlem kimliği: istemci tarafından sağlanan UUID, bağlam ve payload ile eşleşir; tamamlanan işlemlerin güvenli özetleri oturum belleğinde sınırlı tutulur (öneri 128 kayıt). Aynı ID+payload ikinci nesne yaratmaz; farklı payload aynı ID ise conflict. Kayıt sınırında yeni işlem reddedilir, eski ID sessiz atılmaz. Stop/restart yeni oturum ve onay gerektirir. Belirsiz timeout: otomatik yeniden uygulama yok, işlem durumu ve sahne okunur. Tek pending işlem, tek mutasyon; atomik sonuç mümkün olmadığı durumda belirsiz/hata durumu ve yerel kontrol; kısmi oluşturma yalnız kendi yeni veri bloklarını temizler. Genel undo ve diğer nesnelere etkisi ayrı faz.
- Ağ: yalnız loopback, mevcut bearer/Host kontrolleri; POST sadece sabit allowlist endpoint, tek Content-Length, UTF-8 JSON, maksimum 8 KiB, transfer encoding/çift başlık/ekstra gövde reddi, bağlantı süresi ve kuyruk sınırları. Gizli token/pairing/anahtar model girdisi veya log değildir. Hata yanıtı sabit kod, path/traceback yok. Yeni protokol sürümü açık eşleşme; eski bridge uyumsuzluğu fail-closed.
- Araç annotations: tüm state değişimleri readOnlyHint=false; ilk yaratma için destructiveHint=false yalnız mevcut veriye dokunulmadığı kanıtlanırsa; idempotentHint=true yalnız aynı UUID semantiği doğrulandığında; aksi false. openWorldHint=false. MCP doğrulaması güvenlik yetkisi değildir. Yerel onay atlatılmaz.

## 3. Önerilen araç sözleşmesi (henüz sunulmuyor)

| Araç | Girdi | Çıktı | Tür |
|---|---|---|---|
| blender_write_status | {} | mode, scene_id, pending_state, expires_in | read |
| blender_plan_create_cylinder | request_id, scene_id, revision, name, diameter_mm, height_mm | operation_id, preview, awaiting_local_approval | write (pending state) |
| blender_apply_operation | operation_id | state, object_id, measured_mm, revision | write |
| blender_operation_status | operation_id | pending/approved/applied/rejected/expired/unknown, güvenli sonuç | read |

Sahne ve nesne kimlikleri oturum kapsamında opak; yazma yetkisi veya secret değiller. apply isteği yeni parametre kabul etmez. Uygulama anında onay tüketilir; tekrar çağrı yalnız önceki sonucu verir. Plan istemci onayından sonra bile yerel onay bekler. Hata kodları: write_disabled, wrong_scene, stale_revision, approval_required, approval_expired, conflict, invalid_input, limit_reached, unavailable, outcome_unknown. Önerilen protokol sonraki incelemede sabitlenecek.

## 4. Kabul planı

| Kapı | Kanıt |
|---|---|
| K00 | Hedef kişisel normal sohbetten doğru write annotation ile gerçek sentetik probe çağrısı; read-back ve tekrar güvenliği; kullanıcı onayı |
| K01 | Varsayılan read-only ve eski bridge ile yazma reddi; yetkisiz HTTP, yanlış token/host, malformed/oversize JSON, yanlış scene/revision, onaysız/expired/replayed işlem, stop/load/switch fail-closed |
| K02 | Gerçek headless Blender sentetik sahne: Ø100×20 mm ölçümü, mevcut nesneler değişmez; retry tek nesne; isim çakışması, scale, timeout, rollback olumsuz testleri |
| K03 | Windows x64 kaynak/frozen paket, PowerShell ve add-on paket CI; iki ZIP hash, sürüm ve güvenlik incelemesi |
| K04 | Kullanıcı yetkisiyle Windows GUI sentetik sahne, normal ChatGPT üç aşama: plan → yerel onay → gerçek apply; yeni snapshot ve yerel ölçü eşleşir |
| K05 | Stop/revoke sırasında ve sonrasında mutasyon yok, okuma kesilir; ortam temizliği, pano temizliği, /readyz kapanışı; eski 05J paketi geri dönüş |
| K06 | Diğer modelleme yetenekleri için ayrı tipli araçlar, her biri ayrı negatif/pozitif kabul; malzeme, transform, koleksiyon ve undo sonraki adımlar |

Mock, gerçek headless ve canlı GUI/ChatGPT kanıtları ayrı tutulacak. K00–K06 şu anda NOT RUN. Mevcut 05J CI sonucu 05K doğrulaması değildir.

## 5. Sürüm ve geri dönüş

05J branch/PR #14, mevcut artifact ve salt okunur eklenti korunur. 05K geliştirme ayrı branch ve taslak PR. Ana dal birleştirme, ücret, yeni dış hizmet, yetki genişletme, canlı yerel çalıştırma yok. İlk probe kodu ve paketi ayrı commit ile hazırlanacak; yerel çalışma açık izin sonrası. Pano otomatik temizleme ve Ctrl+C traceback iyileştirmesi ayrı iş olarak açık. Yeni sürüm numarası probe/paket uygulaması sırasında sabitlenecek. Bu tasarımın onaylanması üretim sahnesine yazma veya genel Python erişimi anlamına gelmez.

## 6. K00 gerçekleşen sonuç

BC-TEST-011 v0.0.11-k00: normal kişisel Plus sohbetinde gerçek write-class çağrısı, kullanıcı sohbet onayı, 0→1, bağımsız read-back, aynı UUID replay ve 1 final PASS. Kaynak/frozen CI annotation doğrulaması mevcut. Ayrı platform onay UI gözlemi yok. /readyz erişilemez ve dört ortam değişkeni False; çocuk süreç ve pano geçmişi ayrı doğrulanmadı. [Kanıt](../07_Reports/PHASE_05K_K00_WRITE_PROBE.md). K00 fizibilite kapısı PASS; offline K01 geliştirilebilir, sonraki canlı pilot öncesi kapanış açıkları kontrol edilir. K01–K06 kabulü henüz yok.

## 7. K01 gerçekleşen sonuç (R2)

BC-TEST-013 R2 live functional PASS, 2026-12-17: user opened dedicated unsaved Blender 5.3.1 GUI (Connector tab visible), started local pilot and existing Secure MCP Tunnel. Normal ChatGPT discovered exactly status/plan/operation tools. Actual status returned revision 0; actual plan returned pending, preview BC_TEST_013_R2_Cylinder Ø100x20 mm; user confirmed local approval; actual operation_status returned approved for the same operation and preview, revision 0. After user clicked Stop and revoke K01, actual status and operation_status both returned unavailable. This is functional live readback/revocation evidence; no geometry/apply exposed. User PowerShell reports False for CONTROL_PLANE_API_KEY, BLENDER_CONNECTOR_K01_PAIRING, BLENDER_CONNECTOR_K01_PLAN, BLENDER_CONNECTOR_TUNNEL_REINIT. /readyz command pasted without result, so endpoint shutdown, child-process exit and clipboard history clearance not yet verified; closeout remains open. No secrets, session/scene IDs or screenshots committed. R2 CI evidence above. K02 not started; no main merge. Documentation only [skip ci].

### K01 teknik kapanış ve K02 geçişi

K01 / BC-TEST-013 R2 technical acceptance PASS, 2026-12-17. Final user PowerShell evidence: /readyz at loopback port 8080 with TimeoutSec 3 returned connection failure; Get-Process -Name tunnel-client,BlenderConnectorK01 -ErrorAction SilentlyContinue returned no processes. Together with previous four False environment checks and live revoked-tool failures, technical shutdown verified by user-supplied output. Clipboard history clearance, separate ChatGPT platform approval UI, and final unsaved Blender window closure not independently confirmed; clear clipboard history locally and close dedicated GUI unsaved before any future live pilot. These are recorded residual local hygiene/observation items, not claimed PASS. K01 gate (plan-only security and actual local approval readback) accepted; no geometry performed. K02 may begin offline headless implementation in a new chat as requested, not live apply. K02 acceptance requires actual measured Ø100x20 mm, preserved original objects, exactly one owned object on replay, collision/scale/timeout/rollback negative tests; retain local single-use approval, fail-closed lifecycle and R2 session cap. Keep prior R2 and 05J packages, draft PR #15, no main merge. Documentation-only [skip ci].

## 8. K02 gerçekleşen sonuç — offline PASS

[Detailed K02 evidence](../07_Reports/PHASE_05K_K02_GEOMETRY.md). Source 684b33a, Windows CI 50143855337: actual Blender 4.5.0 and 5.3.1 headless dimensions 100.0×100.0×20.0 mm; 64 segments, 128 vertices, 192 edges, 66 faces. Original scenes preserved and actual authenticated TCP response loss reconciled by operation status; repeat creates no extra object. 129 source tests, prior K01 frozen 6 and K00 frozen 9 regression repeats PASS. K02 offline implementation restricts one successful cylinder per fresh pilot, uses session-memory UUID records, cooperative timeout and terminal unknown/revoke for uncertainty. No crash-persistent guarantee or analytic CAD surface. No live adapter/GUI/tunnel apply, no new package. K03/K04/K05/K06 remain gated; K00/K01/K02 acceptance does not substitute for ONAY 01–03. Retain R2 and draft PR #15, no main merge.

## 9. K03 Windows headless paket sonucu — PASS

[Detailed K03 report](../07_Reports/PHASE_05K_K03_WINDOWS_PACKAGE.md). Pinned 376d2bc, both Windows Blender versions verified, 140 source / 5 new frozen K03 / 6 prior frozen K01 tests each, actual extracted package and launcher repeated. Windows/Ubuntu general pass, macOS source test timeout under investigation. Headless-only bundle, not live adapter; K04 requires explicit local GUI and normal Chat acceptance. Previous packages retained, draft PR and ONAY 01–03 unchanged.

## 10. K04 gerçekleşen sonuç — Windows canlı teknik PASS

BC-TEST-014 R2, pinned ba471aa6. Normal Chat actual four-tool catalog after refresh, pending cylinder Ø100×20 mm, pre-approval apply rejected, local approval readback, actual apply and separate result readback 100.0×100.0×20.0 mm revision 1, matching GUI screenshot, same-object replay revision 1. After Stop and revoke actual reads unavailable and apply outcome_unknown. User PowerShell four False, no named child processes, /readyz unreachable. [Detailed evidence](../07_Reports/PHASE_05K_K04_LIVE_MODELING.md). K04 Windows technical PASS; K05 shutdown subset PASS but rollback to 05J read-only and remaining clipboard-history/GUI closure evidence pending. macOS general cancelled, no Mac claim. K06 not started; no production write, release or main merge. ONAY 01–03 open.
