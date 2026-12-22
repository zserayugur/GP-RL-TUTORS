# Sistem Mimarisi ve Ödünleşimler (WBS 4.3) — v12

*Do RL Tutors Generalize? · Hazırlayan: İrem · v12, 23 Aralık 2026 · Temel: İzlenebilirlik/Mimari taslağı v3 (18 Kasım),
onaylı TÜBİTAK metni (Şekil 1), Karar Dokümanı (Gözlem/Eylem/Ödül), Seray'ın Beceri Grafiği ve Use Case belgesi v2,
24 Kasım danışman görüşmesi (FR-22 onayı), Seray'ın 25 Kasım'da bulduğu "son eylem" eksikliği,
25 Kasım açık-nokta gözden geçirmesi, 28 Kasım gözlem blok yapısı düzeltmesi, 28 Kasım ödül hesabı düzeltmesi,
23 Aralık gözlemdeki bilgi sızıntısı düzeltmesi (Seray bulmuş, NFR-02), 23 Aralık gamma düzeltmesi,
23 Aralık örnek tutarlılığı düzeltmesi (Seray bulmuş), 23 Aralık konu anlatımı kapatma (kod/rapor tutarsızlığı),
23 Aralık yanılgı geri bildirimi de koşulsuz kapatıldı (Seray'ın notu).*

## v11 → v12 değişikliği: yanılgı geri bildirimi (misconception_feedback) de koşulsuz kapatıldı

Aynı tutarsızlık konu anlatımıyla sınırlı değilmiş: rapor "1. dönemde kapalı" derken ikisini birlikte
kastediyor (ikisi de WBS 5.2/5.4 içeriği henüz yazılmamış öğretim eylemleri), ama kod yalnızca konu
anlatımını koşulsuz kapatmıştı — yanılgı geri bildirimi hâlâ eski koşullu kuralla (bilinen bir yanılgıya
bağlı bekleyen yanlış cevap varsa açık) çalışıyordu. `MISCONCEPTION_FEEDBACK_ENABLED = False` eklendi,
`SHORT_LECTURE_ENABLED` ile tamamen aynı desen: eylem uzayı 37 kalıyor, 2. dönemde içerik hazır olunca
`True` yapılınca eski koşullu kural (`_current_misconception[skill] < 0` kontrolü) geri devreye giriyor.
Tutor tarafında yine değişiklik gerekmedi — aynı genel maskelenmiş-eylem-atlama mantığı (Seray, PR #18)
burada da geçerli.

## v10 → v11 değişikliği: konu anlatımı (short_lecture) koşulsuz kapatıldı

Rapor "1. dönemde konu anlatımı kapalı" diyordu, kod bunu izin veriyordu (sadece art arda tekrarı
engelliyordu). `SHORT_LECTURE_ENABLED = False` ile artık koşulsuz maskeleniyor (eylem uzayı 37 kalıyor,
içerik hazır olunca 2. dönemde açılacak). Seray'ın (PR #18, `seray/tutor-uyum`) baseline tutor'ları zaten
**herhangi bir** maskelenmiş eylemi güvenle atlayacak şekilde genelleştirmişti (`RuleBasedTutor`'ın
yardım merdiveni, `FixedCurriculumTutor`'ın yedek mekanizması, `test_sessions_run_with_teaching_actions_closed`)
— bu bayrağı koymak sadece onun zaten desteklediği durumu kalıcı hâle getirdi, tutor tarafında hiçbir
değişiklik gerekmedi.

## v9 → v10 değişikliği: örnek tutarlılığı düzeltildi (Seray bulmuş)

`reward_mode="sampled"` iken gözlemdeki ön test ile ödüldeki ön testin ayrı ayrı örneklendiği fark edildi —
aynı öğrenciye iki farklı (bağımsız örneklenmiş) ön test puanı veriliyordu. Düzeltildi: bu modda ödülün ön
test referansı artık gözlemde zaten çekilmiş tek örneklemi kullanıyor, ikinci bir örnekleme yapmıyor.

## v8 → v9 değişikliği: PPO gamma'sı 0,999'a çekildi (Seray'ın önerisi)

Ödül yalnızca oturum sonunda geliyor (FR-22); H=60 ile SB3'ün varsayılan gamma'sı (0,99) ilk eylemin
katkısını ödüle ulaşana kadar ~%55'e kadar söndürüyordu (0,99⁶⁰≈0,55). 0,999 ile bu ~%94'te kalıyor
(0,999⁶⁰≈0,94), yani kredi ataması (credit assignment) oturumun başındaki eylemlere kadar büyük ölçüde
korunuyor. `src/training/train_ppo.py`'de varsayılan yapıldı, CLI'dan (`--gamma`) değiştirilebilir.

## v7 → v8 değişikliği: gözlemdeki bilgi sızıntısı düzeltildi (Seray bulmuş, NFR-02 ihlali)

Katman 3'teki gözlemin "ön test" bloğu, gizli durumdan hesaplanan `expected_test_score()`'u kullanıyordu —
yani politika, öğrencinin gerçek bilgi düzeyinin düzgün/yumuşak bir fonksiyonunu dolaylı olarak görüyordu.
Bu, onaylı metnin "gizli durum politikanın gözlemine asla verilmez" kuralını ihlal ediyordu; önceki sızıntı
testlerimiz (`HiddenState` alanlarının birebir aynısını arıyordu) bunu yakalayamamıştı çünkü sızıntı türetilmiş
bir değer üzerindendi, ham gizli durum değeri üzerinden değil. Düzeltildi: gözlemdeki ön test artık her zaman
`sampled_test_score()` (gerçek, örneklenmiş, beceri başına 2 soru) kullanıyor; ödül hesabındaki ön test ayrı
bir değişkende (`_pretest_score_for_reward`) tutulup `reward_mode`'a göre hesaplanıyor. Bu ikisinin birbirinden
bağımsız olduğunu doğrulayan yeni testler eklendi.

## v6 → v7 değişikliği: ödül hesabındaki kritik hata düzeltildi (Seray bulmuş)

Katman 3'teki ödül (R = g_norm − Σc(a)) hiçbir zaman gerçek bir kazanç üretmiyordu: son test puanı hesaplanmıyor,
ön testle aynı kabul ediliyordu (kazanç her zaman ~0), ve öğretim eylemleri (ipucu, çözümlü örnek, konu anlatımı)
`student_model`'e hiç iletilmiyordu (öğrenciye bir şey öğretmiyordu). Bu yüzden baseline'lar karşılaştırılamaz,
PPO da öğretmeyi değil oturumu erken bitirmeyi öğrenirdi. Düzeltildi: `reset()`'te ön test, `student_model.
expected_test_score()` ile beceri başına hesaplanıyor; oturum bitiminde aynı fonksiyon son test için tekrar
çağrılıyor; her öğretim eylemi `student_model.teach()`'e iletiliyor. 7 yeni test eklendi, gerçek Simülatör A ile
canlı doğrulandı (60 adımlık bir oturumda pozitif net ödül gözlendi).

## v5 → v6 değişikliği: gözlem blokları beceri-bazlı tasarıma göre düzeltildi

Katman 3'teki gözlem, 4 blokta (ön test, son N cevap, eylem sayaçları, son alıştırma adımı) yanlışlıkla
global/basitleştirilmiş kodlanmıştı; Karar Dokümanı'nın beceri-bazlı tasarımına göre düzeltildi. Yeni
toplam: 117 gerçek boyut (Karar Dokümanı) + 26 rezerve (Elifnaz'ın formal tanımını bekliyor) = 143. Ayrıntı:
Gereksinimler_FR_NFR_v4.md §"v7 → v8 değişikliği".

## v4 → v5 değişikliği: ayrıcalıklı öğretmenin statüsü netleşti (ekip kararı)

**Kâhin/ayrıcalıklı öğretmen baseline değildir** ve Adv(π,k) formülündeki "en güçlü baseline" hesabına
girmez; yalnızca iç kontrol/üst sınır referansı olarak raporlanır (Karar Dokümanı'ndaki "üst sınır, yalnızca
karşılaştırma" ifadesinin netleştirilmiş hâli, 25 Kasım). Katman 4 ve §5 buna göre güncellendi.

## v3 → v4 değişikliği: "son eylem" gözleme eklendi (Seray'ın bulduğu eksiklik)

Seray, onaylı TÜBİTAK metnini (Yöntem §2.1: "genel düzeyde **son eylem**, oturum adımı ve kalan adım oranı
kullanılacaktır") kontrol ederken ortamın "son eylem"i yalnızca maskeleme için (tekrarlayan konu anlatımını
engellemek) tuttuğunu, gözleme hiç koymadığını fark etti. Yani politika "bir önceki adımda ne yaptım?"
bilgisini doğrudan görmüyordu, yalnızca sayaçlardan dolaylı çıkarabiliyordu. Düzeltildi:
`src/core/fraction_tutor_env.py` artık 143 boyutun rezerve kısmından 13'ünü kullanarak son eylem türünü
(7: 6 eylem + "bitir") ve hedeflediği beceriyi (6, "bitir"de boş) gözleme ekliyor. 3 yeni birim testiyle
doğrulandı (`tests/test_fraction_tutor_env.py`).

## v2 → v3 değişikliği: FR-22 onaylandı

**24 Kasım 2026'da hoca, Katman 3'teki ödül tasarımını (FR-22) onayladı** ("ödülle uyumlu olmalı"): eğitimde
A/B simülatörlerinde gizli durumdan hesaplanan beklenen kazanç − maliyet (ayrıcalıklı bilgiyle eğitim), gizli
durumun gözleme asla verilmemesi. Koşul: WBS 8.4 ablasyonları ve gözlem/maske tasarımı bu ana ödül tanımıyla
tutarlı kalmalı. Aşağıdaki katman tablosu ve ödünleşim tablosu buna göre güncellendi.

## v1(taslak v3 içindeki) → v2 değişiklikleri

- **Gözlem boyutu netleştirildi:** Katman 3 ve FR-21 artık **143 boyut** olarak anılıyor (18 Kasım ekip kararı:
  gözlem boyutu ve "bitir" maskesinde Elifnaz'ın formal RL tanımı esas alınır). Zeynep'in karar dokümanındaki
  ~117 boyut / ilk 5 adım maskesi **artık geçerli değil**; bu, uygulanan `src/core/fraction_tutor_env.py`
  iskeletiyle de tutarlı (143-dim `Box`, `MIN_STEPS_BEFORE_FINISH = 6`).
- **Katman 4 kabul kriterine not eklendi:** Eğitim simülatörleri yalnızca A/B değil, **BKT-PFA karışımını** da
  kapsamalı (onaylı metin, Yöntem §2.1 ve B. Şekil 1 — "BKT, PFA ve BKT-PFA karışımı").
- **NFR-02 (bilgi sızıntısı) artık doğrulanmış durumda:** Birim testi yazıldı ve geçiyor
  (`tests/test_fraction_tutor_env.py`, 11 test — gizli durumun `reset()`/`step()` çıktısına hiçbir biçimde
  sızmadığını doğrular).
- **Ayrıcalıklı öğretmenin statüsü değişmedi** — hâlâ hocaya sorulacak (bkz. §5).

## 1. Genel yaklaşım

Mimari, TÜBİTAK Şekil 1'i izler: veri ve içerik katmanı üç öğrenci simülatöründen ayrılır; simülatörler ortak yanıt
şemasıyla Gymnasium ortamına bağlanır. Politika hangi simülatörün kullanıldığını görmez, yalnızca ortak gözlem
vektörünü alır ve aynı eylem uzayından seçim yapar. Böylece RQ2'de ölçülen kayıp arayüz farkından değil öğrenci
modelinden kaynaklanır.

## 2. Katmanlar

| Katman | Sorumluluk | Gereksinimler |
|---|---|---|
| 1 · Alan, veri ve içerik | Beceri grafiği (yapılandırma dosyası), SQLite soru/içerik havuzu, ASSISTments ve Eedi ön işleme betikleri. Öğretmen içeriği taslak → onay bekliyor → onaylandı/reddedildi durumlarından geçer; deneyler onaylı havuzun sürümlü anlık görüntüsüyle çalışır. | FR-01–12, FR-32 |
| 2 · Öğrenci simülatörleri | A (BKT), B (AFM/PFA), C (LLM, yalnızca test). Hepsi aynı reset/step/response sözleşmesini ve ortak yanıt şemasını (doğruluk, seçilen şık, yanılgı kodu) uygular. | FR-13–17 |
| 3 · Gymnasium ortamı | POMDP: 37 eylem, eylem maskesi (**uygulandı**: ön koşul eşiği 0,6, yanılgı geri bildirimi, tekrarlayan konu anlatımı — havuz tükenmesi maskesi WBS 5.2 bekliyor), **143 boyutlu** yalnızca gözlenebilir gözlem (**son eylem artık dahil**, 25 Kasım düzeltmesi), R = g_norm − Σ c(a) (FR-22, **onaylandı — hoca, 24 Kasım**). Oturum "bitir" eylemiyle (6. adımdan sonra açılır) veya **H = 60** adımda biter, ardından son test yapılır. | FR-18–22, FR-33, FR-38 |
| 4 · Eğitmen politikaları | 3 baseline, LinUCB, MaskablePPO (SB3). Ayrıcalıklı öğretmen (kâhin) **baseline değil** — yalnızca üst sınır/iç kontrol referansı, Adv formülüne girmez (**ekip kararı, 25 Kasım**). Eğitim simülatörleri **BKT, PFA ve BKT-PFA karışımını** kapsar. Politika tarafındaki BKT izleyicisi (**uygulandı**, `src/core/bkt_tracker.py`) tahmini ustalığı yalnızca gözlenen cevaplardan hesaplar — hangi simülatör (A/B/C) kullanılırsa kullanılsın aynı şekilde çalışır, gizli duruma hiç erişmez. | FR-23, FR-24, FR-34 |
| 5 · Deney ve değerlendirme | Yapılandırma + tohum ile tek komut; çapraz simülatör matrisi, DR ve K0–K3 ablasyonları; bootstrap GA, Wilcoxon + Holm, A12; eylem dağılımı ve ödül sömürüsü raporu. | FR-25–27, FR-35, FR-36, FR-39, FR-40 |
| 6 · Arayüz (Streamlit) | Araştırmacı paneli (oturum kaydından tekrar oynatma, matris), öğrenci demo, içerik yükleme/onay ekranları; giriş ve rol tabanlı erişim. | FR-09–11, FR-28–31, FR-37 |

Politika hangi simülatörün kullanıldığını görmez: A, O ve R üç simülatörde aynı; yalnızca T ve Z değişir.
Gizli durum yalnızca eğitim ödülünde ve UC-07 inceleme ekranında kullanılır.

## 3. Tasarım kararları ve ödünleşimler

| Karar | Kazanç | Bedel / risk |
|---|---|---|
| Ortak gözlem/eylem/ödül; yalnızca T ve Z değişir | RQ2'deki kayıp arayüz farkına değil öğrenci modeline bağlanabilir. | LLM'in zengin çıktısı (güven, serbest metin) politikaya verilemez. |
| Eğitimde beklenen puan ödülü (gizli durumdan) | Ölçüm gürültüsü eğitim sinyalinden çıkar. | Ayrıcalıklı bilgi; sızıntı riskine karşı ödül ve gözlem kodu ayrı modülde (**doğrulandı**: `_build_observation` gizli duruma erişmiyor, birim testiyle kontrol edildi). **Onaylandı** (hoca, 24 Kasım — FR-22); WBS 8.4 ablasyonları bu ödül tanımıyla tutarlı kalmalı. |
| BKT izleyicisi politika tarafında | Kısmi gözlemlenebilirlikte geçmişin özeti; maske gizli duruma dayanmaz. | İzleyici yanılırsa maske gereksiz eylemleri kapatabilir. |
| SQLite + sürümlü anlık görüntü | Tek dosya, kurulum yok; deneyler sonradan eklenen içerikten etkilenmez. | Çok kullanıcılı eşzamanlı yazma sınırlı (demo için yeterli). |
| Streamlit arayüz | Python ekibi için hızlı; 1. dönem 9.1 ile uyumlu. | Rol tabanlı erişim ve çok ekranlı akış için ek iş gerekir (2. dönem). |
| Yerel LLM + önbellek | Maliyet sınırlı, tekrarlanabilir yanıtlar. | Yerel modelin kalitesi büyük modellerden düşük olabilir. |

## 4. Genişletme kuralı

Yeni simülatör ortak sözleşmeyi uygulayınca mevcut politikalarla test edilir (NFR-10 — bkz. `FakeStudentModel`
entegrasyon testi). Yeni eylem eklenirse içerik kaydı, simülatör etkisi, gözlem sayacı, maske, maliyet ve birim
testleri birlikte güncellenir.

## 5. Açık noktaların durumu (25 Kasım; ayrıntılı tablo: Gereksinimler_FR_NFR_v4.md §2)

- ~~**FR-22 ödülü**~~ — ✅ 24 Kasım'da onaylandı.
- ~~**Ayrıcalıklı öğretmen**~~ — ✅ 25 Kasım'da ekip kararıyla netleşti: baseline değil, bkz. Katman 4.
- ~~**2. dönem WBS**~~ — ✅ ekip kararı: GP-1'de taslak kalır, GP-2'de kesinleşir.
- **S1 → S3 oku, BKT izleyicisi tasarımı, eylem maliyetleri/λ, içerik dili, maske eşiği güvenlik
  kuralları:** hâlâ hocaya sorulacak/bilgi verilecek — bkz. Gereksinimler_FR_NFR_v4.md §2.1–2.2 (tam liste
  ve gerekçeler orada).
