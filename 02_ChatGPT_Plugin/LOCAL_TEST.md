# Yerel Probe test prosedürü (v0.0.2)

1. Güncel ChatGPT Desktop uygulamasını aç. Web tarayıcısı veya bulut sohbeti yerel stdio için kabul yüzeyi değildir. Yerel çalışan normal Chat sohbeti seçilebiliyorsa önce mevcut kişisel Probe ile dene; yoksa yüzey kısıtını kaydet.
2. Alternatif: bu özel deponun phase-00-feasibility dalını yerel klasöre GitHub Desktop veya git ile al. Repo root'taki .agents/plugins/marketplace.json, Probe klasörüne işaret eder. Uygulamayı yeniden başlat; yerel proje/klasör bağlamından Plugins Directory'de Blender Connector Development kaynağını ve Blender Connector Probe'u bul. Kur/etkinleştir; hesap kopyasıyla çakışma varsa yalnız test edilen kopyayı etkin tut. İstemci bu yerel kaynağı göstermiyorsa zorunlu destek var sayma.
3. Yeni yerel normal Chat sohbetinde eklentiyi seç ve BC-TEST-002 challenge ile connector_ping gerçek çağrısını iste.
4. Beklenen gerçek araç yanıtı: status ok, aynı challenge, runtime_os Darwin veya Windows (hedef cihaz), probe_version 0.0.2, blender_connected false. Linux yanıtı hedef cihaz kanıtı değildir.
5. Araç yoksa Desktop sürümünü, işletim sistemini, Chat/Work/Codex ve local/cloud yüzeyini, katalog görünürlüğünü ve tam hata mesajını kaydet.
6. İsteğe bağlı yerel teşhis: macOS'ta python3 --version; Windows'ta python3 --version ve py -3 --version. Windows py başarılı ama python3 başarısız ise manifest launcher uyarlaması ayrı revizyon olarak yapılır. Yerel Python testi ChatGPT entegrasyon testi değildir.
7. Her iki yerel kurulum da engellenirse istemci/plan yetkisi ve destek kanalı araştırılır. Codex çalışsa bile hedef Chat testi geçmez. Genel internet tüneli kurulmaz; Blender dosyaları kullanılmaz.

Belge: https://developers.openai.com/plugins/build/plugins ve https://developers.openai.com/plugins/deploy/desktop-only .
