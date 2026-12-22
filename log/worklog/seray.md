# İş günlüğü — Seray

En yeni kayıt en üstte.

## 2026-12-23 — LinUCB yeni ön teste geçti, tutorlar kapalı eylemlere hazır (WBS 7.2, 8.1)

- **Ne yapıldı:**
  - `run_linucb.py` içindeki geçici ön test örneklemesi (`SampledPretest`, `--pretest`) kaldırıldı. PR #16'dan sonra ortam zaten örneklenmiş ön test verdiği için iki kez örnekleniyordu (İrem fark etti).
  - Kural tabanlı tutor, maskeli yardım adımını atlıyor: konu anlatımı kapalıysa üçüncü yanlışta da çözümlü örnek veriyor.
- **Sonuç / dosyalar:** `src/core/run_linucb.py`, `src/core/baseline_tutors.py`, `tests/test_linucb_tutor.py`, `tests/test_baseline_tutors.py`. Birleşik kodda 290 test geçti.
- **Kararlar / açık noktalar:** 22 Aralık'taki baseline, LinUCB ve K0–K3 sayıları eski ortamla alındı, rapora konmayacak. Kontrol koşusunda (anlatım ve geri bildirim yerel denemede kapalı) sıralama değişmedi. Kesin sonuçlar maske main'e girince alınacak.
- **Kimi etkiliyor:** İrem: konu anlatımı ve yanılgı geri bildirimi artık ortamda maskelenebilir. Maske gelince `tests/test_fraction_tutor_env.py` içinde bu iki eylemi doğrudan kullanan 3 test uyarlanmalı.
- **Sıradaki adım:** Maske main'e girince bütün sonuçları yeniden almak.

## 2026-12-22 — LinUCB tutor (WBS 8.1)

- **Ne yapıldı:** LinUCB yazıldı (Li ve ark. 2010 [31], eylem başına ayrı doğrusal model). Her adımda yalnız gözleme ve maskeye bakıp o adım için en kazançlı eylemi seçer, oturumun kalanını düşünmez. Eğitim, kaydetme/yükleme ve karşılaştırma betiği hazır.
- **Sonuç / dosyalar:** `src/core/linucb_tutor.py`, `src/core/run_linucb.py`, `tests/test_linucb_tutor.py` (27 test). Simülatör A, 1.000 öğrenci, çarpan 1,0, 10 eğitim seed'i, ön sonuç (g_norm / maliyet / net ödül): LinUCB 0,192 / 19,4 / 0,134; kural tabanlı 0,304 / 58,2 / 0,130. Net ödül farkı +0,004 (%95 GA −0,004 ile +0,013), yani anlamlı fark yok; kazançta kural tabanlı daha iyi. H1 kazanç üzerinden kurulu olduğu için LinUCB için şu an desteklenmiyor.
- **Kararlar / açık noktalar:**
  - Varsayım (onay bekliyor): öğrenme sinyali = o adımın g_norm'a katkısı − λ·maliyet. Toplamı ortamın ödülüne eşit. Gizli durumdan yalnız eğitimde hesaplanır (DD-06), tutor görmez. Yalnız BKT izleyicisine dayanan sinyal denendi, zayıf kaldı (net 0,022), çünkü izleyici ipucu ve örnekte değişmiyor.
  - **Sızıntı:** ortam, gözlemdeki ön test alanına gizli durumdan hesaplanan kesin puanı koyuyor; 1.000 öğrencinin hepsinde hangi becerinin bilindiği buradan okunabiliyor (NFR-02, FR-TUT-04'e aykırı). LinUCB'de beceri başına 2 soruluk örneklenmiş ön test kullanıldı (UC-02); ortam değiştirilmedi. Kesin puanla net ödül 0,154'e çıkıyor.
- **Kimi etkiliyor:** İrem: PPO aynı gözlemi kullandığı için uzun eğitimlerden önce ortamda düzeltilmeli.
- **Sıradaki adım:** PPO ile aynı koşullarda karşılaştırma.

## 2026-12-22 — İpucu/örnek koşulları K0–K3 (WBS 6.4)

- **Ne yapıldı:** 2×2 ablasyon koşulları eklendi: K0 ikisi de etkisiz, K1 yalnız ipucu, K2 yalnız çözümlü örnek, K3 ikisi de etkili (= mevcut varsayılan). Koşul ve çarpan ayardan seçiliyor. Etkisiz eylem öğretmiyor ama seçilebiliyor ve maliyeti aynı; maske ve gözlem değişmediği için bütün tutorlar aynı kodla çalışıyor.
- **Sonuç / dosyalar:** `src/core/ablation_conditions.py`, `src/core/run_ablations.py`, `tests/test_ablation_conditions.py` (42 test; MaskablePPO dört koşulda da kısa duman testini geçti). Simülatör A, 1.000 öğrenci, çarpan 1,0, kural tabanlı tutor g_norm: K0 0,281; K1 0,300; K2 0,287; K3 0,304. Bunlar çarpan varsayımımızın sonucu, bulgu değil.
- **Kararlar / açık noktalar:**
  - İş planı yalnız "2×2 (K0–K3)" diyor; K1 = ipucu, K2 = örnek numaralaması bizim seçimimiz.
  - Rapor, konu anlatımının 1. dönemde maskeli olduğunu yazıyor; ortamda maskeli değil. K0'da da anlatım öğretmeye devam ediyor. Ekip kararı gerekli.
- **Kimi etkiliyor:** İrem: 8.4 için `train_ppo.py` ortamı `make_condition_env(koşul, çarpan)` ile kurmalı.
- **Sıradaki adım:** 8.4 ablasyon koşuları (PPO bağlandıktan sonra).

## 2026-12-22 — Ön/son test soruları taslağı (WBS 5.2)

- **Ne yapıldı:** Kısa cevaplı 48 test sorusu yazıldı: 6 beceri, beceri başına 4 çift. Çiftin iki sorusu aynı biçimde ve zorlukta, sayıları farklı (biri ön test, biri son test için).
- **Sonuç / dosyalar:** `src/data_prep/draft_test_items.py`, `data/processed/test_items_draft.json`, `tests/test_test_items.py` (50 test; cevaplar soru metninden bağımsız olarak yeniden çözülüyor, öğretim taslaklarıyla çakışma yok).
- **Kararlar / açık noktalar:** Taslak, durum `pending`. Eşit değerler aynı cevap sayıldığı için (UC-21) "sadeleştirin" türü soru yazılmadı. `known_wrong_answers` (yanlış değer → yanılgı) için SQLite şemasında henüz tablo yok.
- **Kimi etkiliyor:** 6.3 kısa cevap puanlamasını yazacak kişi.
- **Sıradaki adım:** Gözden geçirme; onaylanan soruları SQLite bankasına yükleme.

## 2026-12-22 — Eksik öğretim soruları taslağı (WBS 5.2)

- **Ne yapıldı:** S2 (12), S4 (8) ve S5 (8) için eksik sorular yazıldı; S1'in 17 taslağıyla toplam 45 oldu. Onaylanırsa her beceri en az 20 kullanılabilir soruya ulaşır. Her yanlış şık bir Eedi yanılgısına bağlı. S1'de bir taslak Eedi sorusuyla aynıydı (2/7 = 6/?), değiştirildi.
- **Sonuç / dosyalar:** `src/data_prep/draft_team_items.py`, `data/processed/team_items_draft.json`, `tests/test_team_items.py` (47 test; cevaplar soru metninden bağımsız olarak yeniden çözülüyor).
- **Kararlar / açık noktalar:** Taslakları yapay zekâ yazdı, durum `pending`; ekip onayı olmadan deneyde kullanılmaz. Kolay/zor etiketi geçici kurala göre verildi. Onaylanan sorular henüz SQLite bankasına yüklenmiyor.
- **Kimi etkiliyor:** İrem (soru havuzu tükenince eylem maskesi), Elifnaz (LLM öğrenci bu soruları kullanabilir).
- **Sıradaki adım:** Gözden geçirme; sonra kısa cevaplı ön/son test soruları.

## 2026-12-22 — Üç baseline tutor (WBS 7.2)

- **Ne yapıldı:** Sabit müfredat, rastgele ve kural tabanlı tutor yazıldı. Üçü de yalnızca gözlemi ve eylem maskesini alıyor, gizli durumu görmüyor. Kural tabanlı tutor, BKT izleyicisinin ustalık tahminiyle çalışıyor (mastery learning, eşik 0,95 [10]): beceri öğrenilene kadar soru, yanlışta sırayla ipucu, çözümlü örnek, anlatım.
- **Sonuç / dosyalar:** `src/core/baseline_tutors.py`, `src/core/run_baselines.py`, `tests/test_baseline_tutors.py` (35 test); `src/core/simulator_a_bkt.py` ve `tests/test_simulator_a_bkt.py` (izleyici). Simülatör A, 1.000 öğrenci, çarpan 1,0, ön sonuç (g_norm / maliyet): sabit 0,260 / 72,0; rastgele 0,123 / 34,6; kural tabanlı 0,304 / 58,2. Çarpan 0,5 ve 2,0'da sıralama aynı.
- **Kararlar / açık noktalar:**
  - **Karar (Seray, 22 Aralık):** BKT izleyicisi artık çoktan seçmeli G/S kullanıyor (`make_env()`, `TRACKER_BKT_PARAMS`), çünkü oturumdaki sorular çoktan seçmeli. Eskiden kısa cevap G/S kullanıyordu (S1'de G 0,40 yerine 0,08) ve ustalığı fazla erken ilan ediyordu; o ayarda kural tabanlı tutor 0,243 / 54,4 idi (`--tracker short_answer`).
  - Varsayım (onay bekliyor): sabit ders planının sırası, zor soru eşiği 0,80, yardım sırası. Sonuca bakarak ayarlanmadı.
  - Çarpan: İrem çözümlü örneğin varsayılanını 1,0'da bıraktı (22 Aralık), yukarıdaki sonuçlar da 1,0 ile alındı.
- **Kimi etkiliyor:** İrem: `simulator_a_bkt.py` değişti, izleyici PPO'nun gözlemini de etkiler.
- **Sıradaki adım:** 8.1 LinUCB.

## 2026-11-28 — Use case belgesi: öğrenci

- **Ne yapıldı:** `doc/diagrams/use-case/01_student.puml` (diyagram) ve `student_use_cases.md` yazıldı. UC-01–UC-04, v2 belgesindeki senaryolardan İngilizceye çevrilip ortak tablo biçimine getirildi. v4'te numarasız olan iki ortak alt use case numaralandı: UC-20 (cevabı değerlendirme ve gözlemi güncelleme, UC-03 içerir) ve UC-21 (kısa cevabı puanlama ve yanılgı eşleme, UC-02 ve UC-04 içerir).
- **Açık noktalar:** UC-20 ve UC-21 numaraları ekipçe onaylanmalı; izlenebilirlik tablosuna UC-20 → FR-21, FR-34 ve UC-21 → FR-06, FR-08 eklenmeli (İrem).
- **Tutarsızlık notu:** Önceki v2 belgesindeki UC-05 hem eğitimi hem testi kapsıyordu; yeni belgede UC-14 (eğitim) ve UC-05 (çapraz değerlendirme) olarak ayrıldı. Ekip bu ayrımı onaylarsa v2 senaryosu buna göre güncellenmeli.
- **Sıradaki adım:** Yönetici (UC-11, UC-12), sonra mockup'lar.

## 2026-11-28 — Use case belgesi: diyagram, liste ve açıklama tabloları (öğretmen/araştırmacı, denetçi)

- **Ne yapıldı:** `doc/diagrams/use-case/teacher_researcher_use_cases.md` yazıldı (İngilizce, rapor dili). İki diyagramın altında kısa use case listesi ve 13 use case'in açıklama tablosu var: UC-05, 06, 07, 08, 09, 10, 13, 14, 15, 16, 17, 18, 19. Tablo alanları: aktör, amaç, ön koşul, tetikleyici, ana akış, alternatif akışlar, hata akışları, son koşul, ilişkiler, gereksinimler.
- **Açık noktalar (ekip onayı):**
  - UC-10'da "değişiklik iste" sonucu için *returned* durumu eklendi; onaylı metinde yalnızca taslak, onay bekliyor, onaylandı ve reddedildi var.
  - UC-15 kalibrasyonu pratikte araştırma ekibinin betikle yaptığı iş olarak yazıldı.
  - UC-09/UC-10 numaraları ve akışları Elifnaz'ın senaryolarıyla eşleştirilmeli.
- **Sıradaki adım:** Öğrenci, İçerik Denetçisi ve Yönetici için aynı kalıpta diyagram ve tablolar; ardından mockup'lar.

## 2026-11-28 — Aktör bazlı use case diyagramları (öğretmen ve araştırmacı)

- **Ne yapıldı:** Danışmanın isteğiyle her aktör için ayrı ve detaylı use case diyagramı çizilmeye başlandı. Diyagramlar PlantUML ile yazılıyor: `doc/diagrams/use-case/` (kaynak `.puml`, çıktı `.png`). Ortak stil `doc/diagrams/style.iuml` dosyasında, üretme talimatı `doc/diagrams/README.md` dosyasında.
- **Hazır olanlar:** `03a_teacher_content` (öğretmen, içerik) ve `03b_researcher_experiments` (araştırmacı, deneyler). İrem'in UML yorumları uygulandı:
  - Aktör ile use case arasında oksuz düz çizgi kullanıldı.
  - Alt use case'ler numaralandı: UC-16 içerik durumunu izleme, UC-17 otomatik içerik doğrulama, UC-18 simülatör ve politika seçme, UC-19 sonuçları dışa aktarma (FR-29).
  - Aktör: İrem'in ikinci yorumu üzerine genelleştirme kaldırıldı (alt aktör üst aktörün bütün use case'lerini miras alacağı için yanlış anlama yaratıyordu). Onaylı metne sadık kalınarak tek rol "Teacher / Researcher" kullanılıyor. Alternatif (ekip isterse): "Kayıtlı Kullanıcı" üst aktöründen türeyen ayrı Teacher, Researcher ve Content Reviewer rolleri; bu durumda belgelerde onaylı metinden sapma olarak bir cümleyle belirtilmeli. UC-15'in pratikte araştırma ekibince betikle yapıldığı açıklama tablosuna yazılacak.
  - UC-09 geri geldi: "Review pending content" (İçerik Denetçisi; onay bekleyen içerikleri listeleme ve inceleme). UC-17 yalnızca otomatik doğrulama. Elifnaz'ın senaryo numaralarıyla eşleşmeli.
  - Senaryoya yazılacak: UC-10'daki "düzeltme iste" seçeneği öğretmeni UC-13'e (içerik düzenleme) yönlendirir.
  - İzlenebilirlik önerisi (İrem): UC-13 → FR-09, FR-10; UC-16 → FR-11; UC-17 → FR-10.
  - UC-14 ile UC-05 ayrıldı: UC-14 = bir simülatörde politika eğitip kaydetmek; UC-05 = kaydedilmiş politikaları ve baseline'ları çapraz simülatör matrisinde değerlendirmek.
- **Açık noktalar:** Yeni numaralar (UC-16–UC-19) ve aktör ayrımı ekipçe onaylanmalı. Bu kararlar açıklama tablolarına da işlenecek.
- **Kimi etkiliyor:** İrem (izlenebilirlik tablosuna UC-16–19 eklenmeli), Elifnaz (UC-08–10).

## 2026-11-28 — Danışman toplantısı notları ve GP-1 rapor iş paketleri

- **Ne yapıldı:** Toplantı notları düzenlenip depoya kondu: `log/meetings/danisman_toplantisi_notlari_kasim_sonu.md`. GP-1 raporu için bölüm planı ve iş paketleri taslağı yazıldı: `doc/semester-1/GP1_rapor_is_paketleri_taslak.md` (10 bölüm, 90 sayfa, 4 sequence diyagramı, haftalık plan).
- **Kararlar / açık noktalar:**
  - Eylem uzayı onaylı metinde kesikli (37); toplantıda gerekçe istendi.
  - DQN ve LLM fine-tuning onaylı metinde "genişletme" olarak geçiyor; çekirdeğe alınırsa kapsam değişikliği olarak kaydedilmeli.
  - Toplantı tarihi notlara eklenmeli.
- **Kimi etkiliyor:** Herkes. İş paketi tablosundaki sorumlular öneri; ekip onaylamalı. Elifnaz — LLM maddeleri; İrem — algoritma ve eylem uzayı gerekçesi.
- **Sıradaki adım:** Ekibin bölüm planını onaylaması (H8).
- **Eedi NeurIPS lisansı (danışman görüşü):** Danışman lisansı inceledi; veriyi eğitim ve araştırma amacıyla kullanabiliriz, soru bankasını yayımlamayacağımız için sorun yok. Kural: Eedi NeurIPS verisi (soru resimleri dahil) yalnızca proje içinde kullanılır; türetilen hiçbir şey yayımlanmaz, Git'e konmaz, ekip dışıyla paylaşılmaz. `doc/veri_kaynaklari.md` güncellendi. Böylece 139 resimli kesir sorusu, eksik soruları tamamlamak için iç kaynak olarak yeniden seçenek oldu.

## 2026-11-25 — Eedi NeurIPS lisansı doğrulandı

- **Sonuç:** Resmî sayfa (eedischool.com/projects/neurips-education-challenge) lisansı **CC BY-NC-ND 4.0** olarak veriyor. 24 Kasım kaydındaki "doğrulanamadı" notu artık geçersiz.
- **Soru resimleri:** Sayfaya göre resimler yalnızca model eğitimi için paylaşılmış; başka amaçla kullanılamaz ve paylaşılamaz. **Bu yüzden task 3-4'teki 139 resimli soru soru bankasında kullanılmayacak.** Eksik sorular ekip tarafından yazılacak (25 Kasım kararı).
- **Sorun olmayan:** G/S ve çeldirici olasılıkları gibi sayısal özetleri kullanmak ve raporlamak. Atıf: Wang ve ark. 2020, arXiv:2007.12061 ([25]).
- **Güncellenen dosya:** `doc/veri_kaynaklari.md`, 3. bölüm.

## 2026-11-25 — Karar: eksik sorular ekip tarafından yazılacak (risk 10)

- **Karar (Seray):** S1, S2, S4 ve S5'teki yaklaşık 45 eksik öğretim sorusu ekip tarafından yazılacak. Yanılgılar ve çeldiriciler Eedi'deki yanılgı etiketlerinden alınacak; ASSISTments'ta soru metni olmadığı için oradan soru alınamıyor.
- **Dayanak:** Onaylı metin "proje ekibinin hazırlayıp doğruladığı başlangıç soru bankası"na izin veriyor; risk tablosundaki 10. risk (görselli sorular çıkınca madde azalması) gerçekleşti.
- **Kimi etkiliyor:** Herkes — soru yazımının iş bölümü belirlenmeli. Sorular `item_bank` şemasına `source = 'team'` olarak girecek.

## 2026-11-25 — Simülatör A: 4 öğrenci tipi (TÜBİTAK metnine göre)

- **Karar:** Onaylı TÜBİTAK metni esas alındı: "en az 4 öğrenci profili" (İP5). 5 tipli öneri geri çekildi.
- **Ne değişti:** `src/core/simulator_a_bkt.py` içindeki tipler artık LLM öğrenciyle aynı 4 profil: hızlı öğrenen (T×2), yavaş öğrenen (T×0,5), tahminci (G ve S ×1,5), yanılgısını sürdüren. Böylece üç simülatör aynı tipleri paylaşıyor.
- **Not:** "Yanılgısını sürdüren" tip, yanılgı katmanı (FR-15) gelene kadar kalibre edilmiş öğrenci gibi davranıyor; yalnızca bir işaret taşıyor. Kalibre edilmiş değerler "base" adıyla yalnızca testler için duruyor ve örneklenmiyor. Testler güncellendi, 13/13 geçti (taklit ortamda).
- **Kimi etkiliyor:** İrem — FR-13'teki "4 öğrenci tipi" ifadesi doğru, değişiklik gerekmiyor.
- **Ayrıca fark edilen (İrem):** Onaylı metin gözlemde "son eylem" bilgisini istiyor (genel alanlar: son eylem, oturum adımı, kalan adım oranı). `fraction_tutor_env.py` son eylemi yalnızca maske için tutuyor, gözleme koymuyor. 143 boyuttaki ayrılmış (boş) alana eklenebilir.

## 2026-11-24 — Literatür notları (BKT ve simülatörler)

- **Ne yapıldı:** `ref/papers/notlar/seray_notlar.md` yazıldı. Notlar İngilizce ve hocanın istediği "önceki çalışma – sınırlılık – katkı" düzeninde. Kapsanan makaleler: Corbett & Anderson 1994 (BKT), Badrinath ve ark. 2021 (pyBKT), Käser & Alexandron 2024 (simüle öğrenciler); isteğe bağlı olarak Doroudi ve ark. 2017 (REM).
- **Dayanak:** Seray'ın 2.2–2.3 taslağı ve bugünkü sonuçlarımız. Künyeler onaylı kaynakçadan alındı. Her notta tam metinden doğrulanması gereken noktalar "Check while reading" satırında yazıyor.
- **Kimi etkiliyor:** Background bölümünü yazacak olan herkes.

## 2026-11-24 — Soru bankası iskeleti (WBS 5.2, ilk adım)

- **Ne yapıldı:**
  - TÜBİTAK metnindeki alanlarla SQLite şeması yazıldı: `src/data_prep/item_bank_schema.sql`. Tablolar: beceriler, yanılgılar, sorular, şıklar, anlık görüntüler. Şemada öğretim ve test havuzları ayrı (FR-06), her yanlış şık bir yanılgıya bağlanabiliyor (FR-07), içerik onay durumları var (FR-11) ve sürümlü anlık görüntü alınabiliyor (FR-12).
  - Kurulum betiği yazıldı: `src/data_prep/build_item_bank.py`. Eedi'deki 103 kesir sorusunu şıkları ve yanılgılarıyla yüklüyor. Görselli sorular işaretli kalıyor; `usable_items` görünümüne girmiyor.
  - Veritabanı `data/interim/item_bank.sqlite` konumunda, Git'te değil (Eedi metinleri içeriyor).
- **Sonuç:** 87 kullanılabilir soru ve 101 yanılgı yüklendi. 20 öğretim sorusuna ulaşmak için eksikler: S1'de 17, S2'de 12, S4'te 8, S5'te 8 soru.
- **Ekibin dolduracakları:**
  - Kullanılabilir sorulardaki 261 yanlış şıktan 60'ında yanılgı etiketi yok; onaylı metne göre her yanlış şık bir yanılgıya bağlanmalı.
  - Her sorunun zorluğu (kolay/zor); ortamdaki "kolay soru" ve "zor soru" eylemleri buna dayanıyor.
  - İpucu, çözümlü örnek ve açıklama metinleri.
  - Kısa cevaplı ön ve son test havuzu (beceri başına en az 8 soru).
- **Sıradaki adım:** 25 Kasım'da eksik soruların nasıl tamamlanacağına karar verilmesi.

## 2026-11-24 — Veri kaynakları ve lisans kaydı (NFR-06)

- **Ne yapıldı:** Elifnaz'ın "`.gitignore` kontrolü lisans uyumunu tek başına doğrulamaz" yorumu üzerine `doc/veri_kaynaklari.md` yazıldı. Dört kaynağın (ASSISTments, Eedi Kaggle, Eedi NeurIPS, OpenStax) adresi, lisansı ve projede nasıl kullanıldığı kayıt altında.
- **Bulgular:**
  - ASSISTments'ın açık bir lisansı yok, kullanım koşulları var: veri başkasına verilmez, kod açık olmalı, atıf yapılmalı.
  - Eedi NeurIPS lisansı **doğrulanamadı**. Resmî sayfa açılmadı; bir arama sonucu CC BY-NC-ND 4.0 diyor.
- **Açık nokta:** Eedi NeurIPS lisansı doğrulanana kadar task 3-4 soru resimleri soru bankasında kullanılmamalı.
- **Kimi etkiliyor:** İrem — NFR-06'nın doğrulama yöntemi "`.gitignore` + `doc/veri_kaynaklari.md`" olarak güncellenebilir.

## 2026-11-24 — Eedi NeurIPS: çoktan seçmeli G/S ve çeldirici olasılıkları (WBS 5.5)

- **Ne yapıldı:** `src/data_prep/eedi_neurips_guess_slip.py` yazıldı. Eedi NeurIPS 2020 task 1-2'den 1.513 kesir sorusu ve 1,18 milyon cevap alındı. Beceri başına en fazla 60.000 cevaplık öğrenci örneğiyle pyBKT çalıştırıldı. Veri Git'te değil, çıktılar `data/interim/` klasöründe.
- **Sonuç (çoktan seçmeli G/S):** G 0,39–0,42; S 0,13–0,18; altı becerinin hepsi makul. Görülmemiş öğrencilerde AUC 0,68–0,71. Bu değerler Simülatör A'ya bağlandı (`MC_GUESS_SLIP`): alıştırmalar artık Eedi G/S'siyle, testler ASSISTments G/S'siyle çalışıyor. L0 ve T ASSISTments'tan alınıyor.
- **Çeldirici yoğunlaşması:** En az 50 yanlış cevabı olan 1.151 soruda, en sık seçilen yanlış şık yanlış cevapların ortanca %47'sini alıyor (rastgele seçimde %33). Onaylı metindeki %48 ile tutarlı. Aradaki küçük fark soru seçimi kuralından kaynaklanıyor: bu sefer birden fazla beceriye etiketli sorular çıkarıldı ve yalnızca 6 beceri tutuldu. Soru ve şık bazında olasılıklar `eedi_neurips_celdirici.csv` dosyasında; yanılgı katmanı (FR-15) için hazır.
- **Ek bulgu:** Task 3-4'te görselleri olan 139 kesir sorusu var (`data/images/`). Soru bankası açığı için ek kaynak olabilir; lisans koşulları kontrol edilmeli.
- **Sıradaki adım:** 5.2 soru bankası (S1, S2, S4, S5'te eksik sorular, bkz. 5.4 kaydı).

## 2026-11-24 — Kaggle Eedi kesir soruları ve yanılgı sayımı (WBS 5.4)

- **Ne yapıldı:** Kaggle "Eedi – Mining Misconceptions in Mathematics" verisi indirildi (Seray'ın hesabıyla, Git'te değil). `src/data_prep/eedi_kaggle_fractions.py` betiği S1–S6 kesir sorularını Eedi SubjectId'ye göre seçiyor, yanlış şıkların yanılgı etiketlerini sayıyor ve görsel olabilecek soruları işaretliyor. Çıktılar `data/interim/` klasörüne yazılıyor (Git'e girmiyor).
- **Sonuç:** 1.869 sorudan 103'ü kesir sorusu; 87'si görselsiz. Yanlış şıkların %77'sinde yanılgı etiketi var (101 farklı yanılgı).

  | Beceri | Soru | Görselsiz |
  |---|---|---|
  | S1 | 5 | 3 |
  | S2 | 13 | 8 |
  | S3 | 28 | 26 |
  | S4 | 14 | 12 |
  | S5 | 16 | 12 |
  | S6 | 27 | 26 |

- **Açık nokta (risk):** İP1 başarı ölçütü beceri başına en az 20 öğretim maddesi istiyor. S1, S2, S4 ve S5 bunun altında kalıyor. Seçenekler: (a) ekip, Eedi'deki yanılgı etiketlerini kullanarak eksik soruları yazar (onaylı metin ekip tarafından hazırlanan soruya izin veriyor); (b) yakın konular eklenir (ör. 227 "Simplifying Fractions" → S1, 7 soru). Ekip kararı gerekli.
- **Not:** Görsel işareti sezgisel, elle kontrol edilmeli. Ön ve son test kısa cevaplı ve ekip tarafından yazılacağı için bu sayılar yalnızca öğretim havuzunu etkiliyor.
- **Kimi etkiliyor:** Elifnaz (içerik) ve 5.2 soru bankası.
- **Sıradaki adım:** 5.5 Eedi NeurIPS'ten çoktan seçmeli G/S; ardından 5.2 soru bankası.

## 2026-11-24 — Simülatör A, ilk sürüm (WBS 6.2)

- **Ne yapıldı:** BKT tabanlı Simülatör A yazıldı (`src/core/simulator_a_bkt.py`). Ortamın `StudentModel` arayüzüne uyuyor (`reset`, `answer`). Parametreler 6.1'deki pyBKT sonuçları. 12 birim testi eklendi (`tests/test_simulator_a_bkt.py`).
- **Öğrenci tipleri (öneri):** ortalama, hızlı öğrenen (T×2), yavaş öğrenen (T×0,5), düşük ön bilgili (L0×0,5), tahminci (G ve S ×1,5). Sayı onaylı metinde sabit değil: devir notu ve WBS 5 diyor, FR listesi v4 ise 4 diyor. Ekipçe karar verilmeli; `PROFILES` sözlüğünden kolayca değişir.
- **Varsayımlar (kodda "ASSUMPTION" diye işaretli):**
  - İpucu, çözümlü örnek ve konu anlatımı için ek öğrenme olasılığı çarpan × T olarak alındı; varsayılan çarpan 1 (0,5–2 aralığı, WBS 6.4).
  - Zor soruda G yarıya iniyor, S 1,5 katına çıkıyor.
  - Çoktan seçmeli G/S Eedi'den (5.5) gelene kadar kısa cevap değerleri kullanılıyor.
  - Yanılgı katmanı henüz yok (FR-15, 2. dönem). Bu yüzden geri bildirim eylemi maskeli kalıyor.
- **Kontrol:** 60 adımlık sabit müfredatla 1.000 öğrenci üzerinde ortalama g_norm: ortalama 0,28; hızlı 0,36; yavaş 0,18; düşük ön bilgili 0,40; tahminci 0,18. Tipler beklenen yönde ayrışıyor.
- **Kimi etkiliyor:** İrem — ortamda iki bağlantı eksik:
  1. Alıştırma dışı eylemlerde `student_model.teach(beceri, eylem)` çağrılmalı. Şu an ipucu ve örnek öğrenciyi etkilemiyor.
  2. Oturum başında ve sonunda `expected_test_score()` ile `pretest_score` ve `_post_test_score` doldurulmalı (FR-22). Şu an son test puanı hiç atanmadığı için ödül hep 0.
  - Ayrıca `bkt_params=list(ASSISTMENTS_BKT_PARAMS)` verilirse BKT izleyicisi gerçek parametrelerle çalışır; `bkt_tracker.py`'yi değiştirmeye gerek yok.
- **Not:** Testler gerçek pytest/gymnasium ile değil, bu Mac'te geçici bir taklit ortamla çalıştırıldı (18/18 geçti). Ekipte biri `pytest` ile bir kez çalıştırmalı.
- **Sıradaki adım:** 5.5 Eedi NeurIPS'ten çoktan seçmeli G/S.

## 2026-11-24 — BKT kalibrasyonu (WBS 6.1)

- **Ne yapıldı:** pyBKT 1.4.3 ile S1–S6 için BKT parametreleri (L0, T, G, S) temiz ASSISTments verisinden bulundu. G ve S kısa cevaplı (sa) ve çoktan seçmeli (mc) sorular için ayrı tutuldu; mc yalnızca S2'de var. Öğrenci bazlı 5 katlı çapraz doğrulama yapıldı.
- **Veri:** `assistments_kesir_temiz.csv` (51.131 satır, 2.025 öğrenci). S6'daki 3 çoktan seçmeli satır çıkarıldı, 51.128 satır kullanıldı. Veri Git'te değil.
- **Parametreler (tüm veri):**

  | Beceri | L0 | T | G | S |
  |---|---|---|---|---|
  | S1 | 0,627 | 0,093 | 0,081 | 0,293 |
  | S2 (sa) | 0,633 | 0,066 | 0,489 | 0,045 |
  | S2 (mc) | 0,633 | 0,066 | 0,522 | 0,096 |
  | S3 | 0,752 | 0,089 | 0,110 | 0,198 |
  | S4 | 0,578 | 0,134 | 0,305 | 0,214 |
  | S5 | 0,708 | 0,190 | 0,107 | 0,195 |
  | S6 | 0,608 | 0,015 | 0,424 | 0,202 |

- **Çapraz doğrulama:** Görülmemiş öğrencilerde AUC 0,66–0,74. Altı becerinin hepsinde RMSE ve log-loss, ortalama doğruluğu tahmin eden referans modelden daha iyi.
- **Açık noktalar:**
  - S2'de G yüksek (sa 0,49, mc 0,52; mc makullük sınırı 0,5'i aşıyor). Plan gereği mc G/S Eedi'den alınacak.
  - S6'da T çok düşük (0,015): simülatörde S6 çok yavaş öğrenilir. Hocaya sorulacak.
- **Kimi etkiliyor:** İrem — `src/core/bkt_tracker.py` içindeki `DEFAULT_PARAMS` yer tutucu; bu değerlerle beceri başına parametreye geçilebilir (sa değerleri).
- **Sıradaki adım:** WBS 6.2, beş öğrenci tipli Simülatör A.
