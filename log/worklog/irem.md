# İş günlüğü — İrem

En yeni kayıt en üstte. Biçim için `README.md` dosyasına bak.

## 2026-12-23 — Asıl PPO koşusu bitti: 10 seed × 1M adım, held-out değerlendirme (WBS 8.2)

- **Ne yapıldı:** `evaluate_ppo.py`'deki BKT parametre düzeltmesinden sonra, Simülatör A üzerinde 10
  bağımsız MaskablePPO koşusu (seed 0-9, her biri 1M adım, `gamma=0.999`, `misconception_feedback` +
  `short_lecture` maskeli, `reward_mode="expected"`). Her koşu bitince aynı checkpoint, eğitimde hiç
  görülmeyen 1000 öğrenciyle (`evaluate_ppo.evaluate_checkpoint`, seed 0-999) test edildi — rapora girecek
  sayı eğitim eğrisi değil, bu.
  - **Seed'ler arası sonuç (10 koşunun held-out ortalamalarının özeti):** gain ortalama **0,260** (std
    0,009, min 0,244, max 0,273), reward ortalama **0,170** (std 0,005, min 0,161, max 0,178), maliyet
    ortalama 29,8, adım ortalama 30,1. Seed'ler arası std çok düşük (gain için ~%3,5, reward için ~%3) —
    tek bir şanslı/şanssız koşu değil, tutarlı bir sonuç.
  - Toplam duvar saati ~111 dakika (10 × ~11 dakika).
  - Checkpoint'ler ve eğitim eğrileri `models/checkpoints/ppo_seed{0-9}.zip` / `_monitor.csv`, özet
    `models/checkpoints/ppo_10seed_summary.json` (hepsi `.gitignore`'da, repoya girmiyor).
- **Sonuç / dosyalar:** Kod değişikliği yok, yalnızca deney çalıştırıldı. Sonuçlar bu kayıtta ve
  Seray'a iletildi.
- **Kararlar / açık noktalar:** Bu sayıları eski kural-tabanlı tutor rakamıyla (~0,13, geçersiz) değil,
  Seray'ın aynı main'le yeniden aldığı baseline/LinUCB/K0-K3 sayılarıyla karşılaştıracağız.
- **Kimi etkiliyor:** Seray — kendi sonuçlarını bu PPO sayılarıyla (gain=0,260, reward=0,170) yan yana
  koyacak.
- **Sıradaki adım:** Seray'ın yeniden aldığı baseline/LinUCB/K0-K3 sonuçlarını beklemek; hocayla
  bugünkü toplantıda bu ilk 10-seed sonucu paylaşılabilir.

## 2026-12-23 — evaluate_ppo.py yanlış BKT parametreleriyle ortam kuruyordu (Seray bulmuş)

- **Ne yapıldı:** Seray fark etti: `evaluate_ppo.py` (ve test dosyasındaki bir test) ortamı doğrudan
  `FractionTutorEnv(student_model=SimulatorA(...))` ile kuruyordu — `bkt_params` verilmediği için politika
  tarafı BKT izleyicisi (FR-34) `bkt_tracker`'ın genel yer tutucu (uniform) değerleriyle çalışıyordu. Eğitim
  ise `simulator_a_bkt.make_env()` üzerinden gidiyor, o da `TRACKER_BKT_PARAMS` (fitted L0/T + çoktan
  seçmeli G/S) ile çağırıyor. Yani değerlendirmedeki mastery tahmini (ve ona bağlı ön koşul maskesi),
  politikanın eğitimde gördüğü dağılımla **uyuşmuyordu** — sayı gerçek ama yanlış bir ortamdan geliyordu.
  - `src/training/evaluate_ppo.py`: `evaluate_checkpoint()` artık `make_env(profile=profile)` kullanıyor,
    `FractionTutorEnv`/`SimulatorA`'yı doğrudan kurmuyor.
  - `tests/test_evaluate_ppo.py`: `test_ppo_tutor_always_returns_a_currently_unmasked_action` de aynı
    şekilde `make_env()`'e geçti.
  - Modeli yeniden eğitmedim (aynı checkpoint, `models/checkpoints/ppo_trial_1M_seed0.zip`), yalnızca
    değerlendirmeyi düzeltilmiş ortamla tekrar çalıştırdım: **gain=0,244, reward=0,161, cost=27,5,
    adım=27,4** (önceki yanlış ortamla: gain=0,236, reward=0,151 — fark küçük ama gerçek, 10 seed'lik
    asıl koşuda bu düzeltilmiş hâliyle başlanacak).
- **Sonuç / dosyalar:** `src/training/evaluate_ppo.py`, `tests/test_evaluate_ppo.py`. 296 test geçiyor
  (1 skip).
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray — `evaluate_ppo.py` artık `make_env()`'i kullanıyor, imzasını değiştirirse
  burayı da etkiler.
- **Sıradaki adım:** 10 seed × 1M koşuyu bu düzeltilmiş `evaluate_ppo.py` ile değerlendireceğim.

## 2026-12-23 — Uzun PPO denemesi (1M adım, 1 seed) + held-out değerlendirme harness'i (WBS 8.2)

- **Ne yapıldı:** Seray'ın isteğiyle (yanılgı geri bildirimi maskesi main'e girince) 1M adım/1 seed'lik
  bir deneme koşusu çalıştırdım (`misconception_feedback` + `short_lecture` maskeli, `reward_mode=
  "expected"`, `gamma=0.999`). Bu rapora girmeyecek, amaç ödülün artıp artmadığını ve kural tabanlı
  tutorun eski seviyesine (~0,13) yaklaşıp yaklaşmadığını görmekti.
  - Eğitim eğrisi (33.773 bölüm, 10'luk dilim ortalaması): 0,075 (ilk %10) → 0,169 (son %10), tekdüze
    artıyor ama **kesin bir platoya oturmuş değil** — 1M'e kadar yavaşça yükselmeye devam ediyor. SB3'ün
    kendi `ep_rew_mean`'i (100 bölümlük kayan ortalama) 0,13-0,25 arası salınıyor; bu gürültü, bölüm
    başına ödülün std'si (~0,17) yüksek olduğu için (öğrenci profiline/ön teste göre büyük varyans).
  - **Asıl eksik:** eğitim eğrisi değerlendirme değil (Seray'ın notu, doğru) — eğitimde görülmeyen
    öğrencilerle test gerekiyor. Bunun için `src/training/evaluate_ppo.py` eklendi: eğitilmiş bir
    MaskablePPO checkpoint'ini `baseline_tutors.Tutor` protokolüne saran `PPOTutor` + `run_baselines.
    run_session()`'ı yeniden kullanan `evaluate_checkpoint()`. Baseline/LinUCB ile **aynı ortam, aynı
    held-out öğrenci tohumları (seed 0..999)** — sayılar doğrudan karşılaştırılabilir, ayrı bir metodoloji
    değil. 3 test eklendi (`tests/test_evaluate_ppo.py`).
  - Bu checkpoint üzerinde 1000 görülmemiş öğrenciyle (`--sessions 1000 --seed 0`) sonuç: **gain=0,236,
    reward=0,151, cost=28,5, adım=28,0** (determinist politika). Eylem dağılımı: kolay=%36, zor=%47,
    ipucu=%4, çözümlü örnek=%10, konu anlatımı=%0, yanılgı geri bildirimi=%0 (maske doğru çalışıyor),
    bitir=%3.
- **Sonuç / dosyalar:** `src/training/evaluate_ppo.py` (yeni), `tests/test_evaluate_ppo.py` (yeni).
  Deneme modeli/eğri CSV'si `models/checkpoints/ppo_trial_1M_seed0*` (git'e girmiyor, `.gitignore`).
  296 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** Bu 0,151'i **eski 0,13 ile karşılaştırmıyorum** — Seray o sayıyı yeni
  main'le (sızıntı/anlatım düzeltmeleri sonrası) yeniden alacağını söyledi, karşılaştırmayı o yapacak.
  Platonun 1M'de kesinleşmemiş olması, asıl 10 seed'lik koşuda da aynı adım sayısını (1M) kullanma
  kararını destekliyor (Seray'ın önerisi).
- **Kimi etkiliyor:** Seray — kendi baseline/LinUCB sayılarını yeniden alırken bu PPO sayısıyla (gain=
  0,236, reward=0,151) karşılaştırabilir; `evaluate_ppo.py` onun `run_baselines.SessionResult`/
  `run_session()`'ını değiştirmeden yeniden kullanıyor, imzasını değiştirirse burayı da etkiler.
- **Sıradaki adım:** Onay gelirse 10 seed × 1M adımlık asıl koşuyu başlatacağım.

## 2026-12-23 — Yanılgı geri bildirimi de konu anlatımıyla birlikte koşulsuz kapatıldı (Seray'ın kararı)

- **Ne yapıldı:** Seray, kural tabanlı tutoru kendisi düzeltirken ("worked_example'da dursun" seçeneğini
  uyguluyor, `baseline_tutors.py`'ye dokunmuyorum) rapor tarafında bir tutarlılık noktası belirledi: rapor
  konu anlatımı **ve** yanılgı geri bildirimini birlikte "1. dönemde kapalı" sayıyor, ama ortamda yalnızca
  konu anlatımı (`SHORT_LECTURE_ENABLED`) koşulsuz kapatılmıştı — yanılgı geri bildirimi hâlâ eski koşullu
  kuralla (bilinen bir yanılgıya bağlı bekleyen yanlış cevap varsa açık) çalışıyordu.
  - `src/core/fraction_tutor_env.py`: `MISCONCEPTION_FEEDBACK_ENABLED = False` eklendi, `SHORT_LECTURE_ENABLED`
    ile birebir aynı desen. `action_masks()`'te eski koşullu kural artık yalnızca bayrak `True` iken çalışıyor;
    `False` iken (şimdilik) her beceride koşulsuz maskeleniyor.
  - Tutor tarafında hiçbir değişiklik gerekmedi — Seray'ın PR #18'deki genel maskelenmiş-eylem-atlama mantığı
    (`RuleBasedTutor`, `FixedCurriculumTutor`) herhangi bir kapalı eylemi zaten doğru ele alıyor.
  - Testler: `test_misconception_feedback_opens_after_wrong_answer` (eski koşullu davranışı varsayıyordu)
    `test_misconception_feedback_opens_after_wrong_answer_once_reenabled(monkeypatch)` olarak 2. dönem için
    uykuda kalan yola taşındı (`SHORT_LECTURE_ENABLED` testleriyle aynı desen); yeni
    `test_misconception_feedback_is_unconditionally_masked_in_semester_1` eklendi.
  - `doc/semester-1/Gereksinimler_FR_NFR_v4.md` v8→v9, `doc/architecture/Mimari_Tasarim_v2.md` v11→v12.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`, `tests/test_fraction_tutor_env.py`,
  `Gereksinimler_FR_NFR_v4.md`, `Mimari_Tasarim_v2.md`. 293 test geçiyor (1 skip, +1'den çünkü 2 eski test
  yerine 3 yeni test geldi).
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray — kural tabanlı tutorunu düzeltirken `misconception_feedback`'in artık
  koşulsuz maskeli olduğunu (eski "bekleyen yanlış cevap" koşulunu beklemeden) bilmesi gerekiyor; ama
  PR #18'deki genel mantık zaten bunu kapsıyor, ekstra bir şey yapması gerekmez.
- **Sıradaki adım:** Maske main'e girince uzun PPO eğitimine (WBS 8.2) başlıyorum.

## 2026-12-23 — K0–K3 tanımı tek kaynağa indirgendi (Seray'ın notu)

- **Ne yapıldı:** Seray fark etti: K0–K3 (ipucu×çözümlü örnek 2×2) iki ayrı yerde tanımlıydı —
  benim `src/training/ablations.py`'de (PPO eğitimi için) ve onun `src/core/ablation_conditions.py`'de
  (baseline'lar için, PR #14). Değerler aynıydı ama biri değişip diğeri güncellenmezse sessizce ayrışırdı.
  `src/training/ablations.py` artık kendi K0-K3 sözlüklerini tanımlamıyor, `src/core/ablation_conditions.
  condition_effects()`'i çağırıp sonucu kendi tanımlayıcı isimlerine (`K0_both_off` vb.) eşliyor — tek
  kaynak artık Seray'ın dosyası.
  - Benim dosyamda kalan, gerçekten kendime ait kısım: tek tek çıkarma (konu anlatımı/yanılgı geri
    bildirimi) ve beklenen/örneklemeli ödül koşulları — bunlar onun dosyasında yok, PPO'ya özgü.
- **Sonuç / dosyalar:** `src/training/ablations.py`. Kod/test davranışında değişiklik yok (değerler zaten
  aynıydı), sadece kaynak tekilleşti. Hem kendi testlerim (`tests/test_ablations.py`) hem Seray'ın
  (`tests/test_ablation_conditions.py`) değişmeden geçiyor. Toplam 292 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray — `condition_effects()` artık benim tarafımdan da kullanılıyor, imzasını
  değiştirirse ikimizi de etkiler.
- **Sıradaki adım:** —

## 2026-12-23 — Konu anlatımı koşulsuz kapatıldı (PR #18'le çakışma, Seray'ın çözümü üzerine yeniden yapıldı)

- **Ne yapıldı:** Önceki turda `baseline_tutors.py`'yi de değiştirerek (HELP_LADDER'ı kısaltarak) short_lecture'ı
  kapatmıştım. Push edince Seray'ın PR #18'inin (`seray/tutor-uyum`) **aynı sorunu zaten çok daha iyi çözdüğünü**
  gördüm: `RuleBasedTutor`'ın yardım merdiveni artık maskelenmiş herhangi bir adımı genel olarak atlıyor
  (`HELP_LADDER`'ı değiştirmeden), `FixedCurriculumTutor` zaten yedek mekanizmaya sahipti, ve
  `test_sessions_run_with_teaching_actions_closed` testiyle bunu tüm baseline'lar için doğrulamış. Ayrıca
  benim daha önce işaret ettiğim `SampledPretest` çifte-örnekleme sorununu da kaldırmış.
  - Dalımı (`irem/konu-anlatimi-kapat`) `origin/main`'e sıfırlayıp **yalnızca gerçekten yeni olan kısmı**
    yeniden ekledim: `fraction_tutor_env.py`'deki `SHORT_LECTURE_ENABLED = False` bayrağı ve maskeleme.
    `baseline_tutors.py`'ye hiç dokunmadım — Seray'ın çözümü zaten her türlü maskelemeye dayanıklı.
  - Yalnızca kendi iki testimi (`fraction_tutor_env`'in kendi maskesini test eden) güncellemem gerekti;
    Seray'ın hiçbir testi etkilenmedi.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`, `tests/test_fraction_tutor_env.py` (2 test). Toplam
  292 test geçiyor (1 skip). Kural tabanlı tutor ile canlı doğrulandı — `HELP_LADDER` değişmeden
  (`hint, worked_example, short_lecture`), short_lecture hiç seçilmiyor.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Kimseyi olumsuz etkilemiyor — Seray'ın PR #18'i üzerine temiz şekilde kuruldu, onun
  dosyasına dokunmadım.
- **Sıradaki adım:** —

## 2026-12-23 — Örnek tutarlılığı düzeltildi: aynı öğrenciye iki farklı ön test puanı verilmiyor artık (Seray bulmuş)

- **Ne yapıldı:** Seray, `reward_mode="sampled"` iken gözlemdeki ön test ile ödüldeki ön testin **ayrı ayrı**
  örneklendiğini fark etti — aynı öğrenci için iki bağımsız (ve birbirinden farklı olabilecek) ön test sonucu
  üretiliyordu, oysa gerçekte tek bir test uygulanır. Düzeltildi: `reward_mode="sampled"` iken ödülün ön test
  referansı artık gözlemde zaten çekilmiş olan örneklemin ortalamasını (`self.pretest_scores.mean()`)
  kullanıyor, ikinci bir `sampled_test_score()` çağrısı yapmıyor. `reward_mode="expected"` değişmedi (zaten
  kasıtlı olarak farklı bir mekanizma — ayrıcalıklı/beklenen değer).
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py` (`reset()`). Değişken döndüren sahte modelle
  hedefli yeni bir test eklendi (`test_sampled_mode_reuses_the_observations_pretest_draw_not_a_fresh_one`).
  Toplam 283 test geçiyor (1 skip). Gerçek Simülatör A ile doğrulandı.
- **Kararlar / açık noktalar:** Seray'ın iki sorusuna cevap verdim (ayrı not): gamma zaten merge edildi
  (PR #17); konu anlatımını kapatmaya prensipte katılıyorum ama onun `HELP_LADDER`'ını da güncellemesi
  gerekiyor, birlikte koordine edilmeli.
- **Kimi etkiliyor:** Seray — K0–K3/LinUCB sonuçlarını yeniden alırken bu düzeltme de dahil olmalı.
- **Sıradaki adım:** Konu anlatımı kararı netleşince uygulamak.

## 2026-12-23 — LinUCB merge sonrası: gamma düzeltildi, bir test düzeltildi, iki açık nokta bulundu

- **Ne yapıldı:** Seray'ın LinUCB'si (PR #15) merge edildi, sızıntı düzeltme dalıma aldım.
  - **Gamma:** `src/training/train_ppo.py`'de varsayılan 0,999 yapıldı (Seray'ın önerisi — ödül yalnızca
    oturum sonunda geliyor, 0,99 ile H=60'ta ilk eylemin katkısı ~%55'e sönüyordu). CLI'dan (`--gamma`)
    değiştirilebilir, 2 test eklendi.
  - **Sızıntı testi çakışması:** Seray'ın `test_linucb_tutor.py`'sindeki bir test (
    `test_tracker_signal_does_not_read_the_hidden_state`) eski (sızıntılı) çağrı düzenini bekliyordu,
    benim düzeltmemle çakıştı. Minimal düzeltildi — onun `signal="tracker"` modunun kendisi zaten gizli
    duruma hiç erişmiyordu, sadece env'in kendi iç çağrı sayısı değişti (6+1 → 1+1).
- **Bulduğum, henüz çözmediğim iki şey:**
  1. **`run_linucb.py`'deki `SampledPretest` artık muhtemelen gereksiz/yanlış.** Seray, benim sızıntı
     düzeltmemden önce LinUCB tarafında kendi geçici çözümünü yazmış: `pretest="sampled"` modu, gözlemdeki
     (o zaman hâlâ sızıntılı) ön testi kendi binom örneklemesiyle düzeltiyordu; `pretest="exact"` modu ise
     bilinçli olarak ham/sızıntılı değeri kullanıyordu (muhtemelen karşılaştırma ablasyonu için). Artık
     ortamın kendisi her zaman gerçek örneklenmiş değeri verdiği için: "sampled" modu artık **çifte
     örnekleme** yapıyor (gereksiz, hafif yanlış), "exact" modu ise artık gerçekte "exact"/sızıntılı
     hiçbir şey göstermiyor (adı yanıltıcı). Seray'a sormadan dokunmadım, onun dosyası ve tasarım kararı.
  2. **Konu anlatımını (short_lecture) 1. dönem için kodda kapatma isteği UYGULANAMADI** — Seray'ın kendi
     `baseline_tutors.py`'sindeki kural tabanlı tutor, `HELP_LADDER = (hint, worked_example, short_lecture)`
     ile bu eylemi aktif olarak kullanıyor. Env seviyesinde maskelemeyi denedim, 14 test kırıldı (kural
     tabanlı tutor + ablasyon testleri). Seray'la konuşulmadan bunu uygulayamam — kodda açık kalmaya devam
     ediyor, bu turda geri aldım.
- **Sonuç / dosyalar:** `src/training/train_ppo.py`, `tests/test_train_ppo.py`, `tests/test_linucb_tutor.py`
  (1 satır düzeltme). Toplam 282 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** Yukarıdaki 1 ve 2 numaralı maddeler — Seray'ın kararı gerekiyor.
- **Kimi etkiliyor:** Seray.
- **Sıradaki adım:** Seray'la `SampledPretest` ve `short_lecture` konularını konuşup netleştirmek.

## 2026-12-23 — Gözlemdeki bilgi sızıntısı düzeltildi (Seray bulmuş, NFR-02 ihlali)

- **Ne yapıldı:** Seray, gözlemdeki ilk 6 değerin (ön test) gizli durumdan hesaplanan `expected_test_score()`
  ile dolduğunu fark etti — yani politika, öğrencinin gerçek bilgi düzeyinin düzgün bir fonksiyonunu dolaylı
  olarak görüyordu (NFR-02 ihlali). Benim 8.4 için eklediğim `reward_mode` ayrımı bu sorunu büyütmüştü:
  `pretest_scores` hem gözleme hem ödüle aynı değeri veriyordu. Önceki sızıntı testlerim bunu yakalamamıştı
  çünkü `HiddenState` alanlarının birebir aynısını arıyordu, türetilmiş bir değeri değil.
  - Düzeltme: gözlemdeki ön test artık her zaman `sampled_test_score()` (gerçek, örneklenmiş, beceri başına
    2 soru — Seray'ın önerdiği gibi) kullanıyor, `reward_mode`'dan bağımsız.
  - Ödül hesabındaki ön test ayrı bir alanda (`_pretest_score_for_reward`) tutuluyor, `reward_mode`'a göre
    (beklenen/örneklemeli) hesaplanıyor — bu ikisi artık kasıtlı olarak farklı değerler üretebiliyor.
  - `StudentModel` arayüzüne `sampled_test_score()` eklendi.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`. Seray'ın `tests/test_baseline_tutors.py`
  dosyasında 2 küçük düzeltme (eski varsayıma dayanan testler, minimal ve onun niyetini koruyarak
  güncellendi). `tests/test_fraction_tutor_env.py`'de 2 test düzeltildi, 2 yeni test eklendi (biri doğrudan
  bu sızıntıyı bir daha yakalayacak şekilde: `test_pretest_scores_block_never_uses_expected_test_score`).
  Toplam 211 test geçiyor (1 skip). Gerçek Simülatör A ile doğrulandı.
- **Kararlar / açık noktalar:** Seray'ın LinUCB (8.1) ön sonuçları da geldi — kural tabanlı tutor ile net
  ödülde anlamlı fark yok, ayrı bir not. Onun "LinUCB her adımda bir sinyalle öğreniyor" varsayımı raporda
  belirtilecek, kod tarafımı etkilemiyor.
- **Kimi etkiliyor:** Herkes — bu düzeltmeden önce eğitilmiş hiçbir model yoktu (yalnızca duman testleri),
  yani yeniden eğitim gerektiren bir durum yok.
- **Sıradaki adım:** Gerçek eğitim koşuları bu düzeltmeyle başlayabilir.

## 2026-12-22 — 8.4 Ablasyonlar: K0–K3, tek tek çıkarma, beklenen/örneklemeli ödül

- **Ne yapıldı:** 8.2'nin üzerine 8.4'ü kurdum:
  - `FractionTutorEnv`'e `reward_mode` parametresi eklendi (`"expected"` varsayılan, `"sampled"` —
    Karar Dokümanı'ndaki "gürültülü" koşul). Pre/post test hesabı artık bu moda göre
    `expected_test_score()` ya da `sampled_test_score()`'a yönleniyor. `StudentModel` arayüzüne
    `sampled_test_score()` eklendi.
  - `make_env()`/`build_env()`/`train()` artık `action_effects` geçersiz kılmayı destekliyor (K0–K3 ve
    tek tek çıkarma için gerekli).
  - `src/training/ablations.py`: 7 koşul tanımlı — K0 (ikisi de kapalı), K1 (yalnız ipucu), K2 (yalnız
    çözümlü örnek), K3 (ikisi de açık = proje varsayılanı), konu anlatımını çıkarma, yanılgı geri
    bildirimini çıkarma, örneklemeli ödül. CLI: `python -m src.training.ablations --condition K0_both_off
    --timesteps ... --seed ...`.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`, `src/core/simulator_a_bkt.py` (`make_env`),
  `src/training/train_ppo.py`, `src/training/ablations.py` (yeni). 2 yeni test dosyası
  (`tests/test_ablations.py`, `tests/test_fraction_tutor_env.py`'ye eklenenler). Toplam 210 test geçiyor
  (1 skip). CLI canlı denendi, çalışıyor.
- **Kararlar / açık noktalar:** H5 (yanlış varsayım testi, eğitim 1×/test 0,5×-2×) ayrı bir eğitim koşulu
  değil, değerlendirme zamanı karşılaştırması — bu yüzden listede yok, WBS 8.3/değerlendirme kapsamında ele
  alınacak. Domain randomization (DR) henüz yok (2. dönem, D2-13).
- **Kimi etkiliyor:** Herkes — RQ1/RQ3 deneyleri bu 7 koşulu kullanabilir.
- **Sıradaki adım:** Gerçek (kısa değil) eğitim koşuları ile NFR-04 performans ölçümü; H5 değerlendirme
  karşılaştırması (WBS 8.3 kapsamında).

## 2026-12-22 — 8.2 MaskablePPO: ilk eğitim geçişi çalışıyor

- **Ne yapıldı:** 7.1 ve 7.3 bitince en acil kalan iş olan 8.2'ye geçtim. `stable-baselines3` ve
  `sb3-contrib` kuruldu. Simülatör A, sb3-contrib'in standart `ActionMasker` sarmalayıcısıyla MaskablePPO'ya
  bağlandı (`src/training/train_ppo.py`, CLI: `python -m src.training.train_ppo --timesteps ... --seed ...`).
  Maskenin eğitim sırasında **gerçekten** uygulandığını (sessizce atlanmadığını) `get_action_masks()` ile
  ayrıca doğruladım — bu, ablasyon/deney tasarımının geçerliliği için kritik bir kontrol.
- **Sonuç / dosyalar:** `src/training/train_ppo.py` (yeni), `tests/test_train_ppo.py` (2 duman testi — tam
  yakınsama testi değil, boru hattının çökmeden çalıştığını doğruluyor). `requirements.txt`'e
  stable-baselines3==2.9.2, sb3-contrib==2.9.2 eklendi. Toplam 65 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** Bu ilk geçiş — tek komutla deney/yapılandırma sistemi (FR-25), tohum taraması
  ve gerçek eğitim süresi/performans ölçümü (NFR-04, "100 bin adım < 30 dk") henüz yok, WBS 7.3/8.3 kapsamında
  ekipçe genişletilecek.
- **Kimi etkiliyor:** Herkes — RQ1 deneyleri ve 8.4 ablasyonları artık bu betik üzerine kurulabilir.
- **Sıradaki adım:** 8.4 ablasyonları (K0–K3, beklenen/örneklemeli ödül) için `train_ppo.py`'yi
  yapılandırılabilir hâle getirmek; gerçek bir eğitim koşusuyla NFR-04'ü ölçmek.

## 2026-12-22 — 7.1 doğrulandı, 7.3 tekrarlanabilirlik kurulumu tamamlandı (NFR-01)

- **Ne yapıldı:** Ekip durum raporunda 7.1 ("ödül bağlanacak") hâlâ ◐ görünüyordu; kontrol ettim, 28
  Kasım'daki düzeltme (expected_test_score/teach bağlantısı) zaten main'de ve çalışıyor — rapor güncel
  değilmiş. Asıl eksik olan 7.3'teki tekrarlanabilirlik kurulumuydu, onu tamamladım:
  - `gymnasium.utils.env_checker.check_env` ile ortamı resmi kontrolden geçirdim (onaylı metnin "environment
    checker" şartı). İki şey buldu: (1) gözlem sınırları -inf/+inf'ti, oysa her bileşen gerçekten [0,1]
    aralığında — `observation_space` artık `low=0, high=1` (daha doğru, PPO için de daha iyi); (2) checker
    `action_space.sample()` ile maskeyi hesaba katmadan rastgele eylem seçiyor, bizim ortam maskelenmiş
    eylemde kasıtlı olarak hata fırlatıyor — bu bir hata değil, **rastgele baseline'ın da maskeyi kullanması
    gerektiğinin kanıtı**. Checker'ı maske-farkında örneklemeyle geçirdim, kalıcı test olarak eklendi.
  - Tam-pipeline tekrarlanabilirlik testi: aynı tohumla 60 adımlık bir oturum (Simülatör A + izleyici dahil)
    iki kez çalıştırılıyor, eylemler/ödüller/gözlemler birebir aynı çıkıyor mu diye doğrulanıyor.
  - `requirements.txt`'teki `>=` sınırları tam sürüme sabitlendi (gymnasium 1.4.0, numpy 2.5.5, pytest 9.2.0) —
    yoksa ileride bir sürüm güncellemesi "aynı tohum, farklı sonuç" riskine yol açabilirdi.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py` (`observation_space` düzeltildi), `requirements.txt`,
  `tests/test_env_checker.py` (yeni, 3 test). Toplam 63 test geçiyor (1 skip). `Gereksinimler_FR_NFR_v4.md`
  NFR-01 satırı güncellendi.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray — rastgele baseline'ı (FR-23) yazarken `env.action_masks()` ile filtrelemeli,
  `action_space.sample()`'ı doğrudan kullanmamalı.
- **Sıradaki adım:** 8.2 MaskablePPO (sb3-contrib kurulumu ve ilk eğitim denemesi).

## 2026-11-28 — Düzeltme geri alındı: worked_example çarpanı 1,0'a döndü (Seray'ın ikazı, WBS 6.4)

- **Ne yapıldı:** Bir önceki kayıttaki düzeltmem (çarpanı 2,0'a çekmek) yanlıştı, Seray haklı olarak geri
  çevirdi. İki sorun: (1) iş planındaki H5 testiyle çelişiyordu — "eğitim 1×, test 0,5× ve 2×" kararı var,
  eğitimde 2,0 kullanmak bu testi bozardı; (2) 2,0 kaynaktan ([51] Sweller & Cooper) çıkan bir sayı değildi,
  biz varsaydığımız aralığın ([0,5, 2]) en üst ucuydu — sabitlersek tutor örneği sırf biz öyle ayarladığımız
  için seçer, bu hocanın sorgulayacağı bir döngüsellik olurdu. Çarpan **1,0'a geri alındı** (hint ile eşit);
  1,0'da çözümlü örneğin (maliyet 1,5) ipucundan (maliyet 1,0) fazla öğretmemesi **1,0'ı biz seçtiğimiz için
  ortaya çıkan bir sonuç** — raporda "bulgu" değil "varsayımımızın sonucu" diye yazılacak. Çarpan hâlâ
  `action_effects` ile ayarlanabilir; sonuçlar 0,5/1,0/2,0 için ayrı ayrı koşulup raporlanacak.
- **Sonuç / dosyalar:** `src/core/simulator_a_bkt.py` (`DEFAULT_ACTION_EFFECTS` geri alındı, yorum satırları
  gerekçeyle güncellendi). Önceki "dominasyon olmasın" testi kaldırıldı; yerine iki test eklendi: varsayılanın
  1,0'da kaldığını doğrulayan test, çarpanın `action_effects` ile gerçekten ayarlanabildiğini (0,5 vs 2,0
  öğrenme hızını değiştiriyor) doğrulayan test. Toplam 60 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** Nihai çarpan değeri (ya da sabit mi, duyarlılık taraması mı) hâlâ hocaya
  sorulacak — λ ve eylem maliyetleri ile aynı kategori.
- **Kimi etkiliyor:** Seray — baseline'lara başlayabilir.
- **Sıradaki adım:** —

## 2026-11-28 — worked_example artık hint tarafından domine edilmiyor (WBS 6.4, Seray bulmuş)

- **Ne yapıldı:** Seray, `DEFAULT_ACTION_EFFECTS`'te ipucu ve çözümlü örneğin öğretim çarpanının ikisinin de
  1,0 olduğunu fark etti; çözümlü örnek ipucundan daha pahalı (1,5 vs 1,0) ama aynı miktarda öğretiyordu —
  yani tutorun onu hiç seçmesi için mantıklı bir sebep yoktu (strictly dominated). [51] Sweller & Cooper
  (1985) kaynağına dayanarak çözümlü örneğin çarpanı varsayılan aralığın ([0,5, 2]) üst ucuna (2,0)
  çekildi; ipucu nötr merkezde (1,0) kaldı. K0–K3 ablasyonu zaten `action_effects` parametresiyle bu
  değerleri geçersiz kılabiliyor, etkilenmedi.
- **Sonuç / dosyalar:** `src/core/simulator_a_bkt.py` (`DEFAULT_ACTION_EFFECTS`). 1 yeni regresyon testi
  (`tests/test_simulator_a_bkt.py`) — çözümlü örneğin maliyet başına etkisinin ipucundan kesinlikle daha
  iyi olduğunu doğruluyor. Toplam 59 test geçiyor (1 skip).
- **Kararlar / açık noktalar:** Bu hâlâ bir varsayım (literatürle sınırlı ama kesin değil); nihai sonuçlardan
  önce duyarlılık analizi/hoca onayı gerekebilir — aynı kategori λ ve eylem maliyetleri gibi.
- **Kimi etkiliyor:** Seray — baseline'ları yazmasını engellemiyor ama son sonuçlardan önce bitmesi gerekiyordu.
- **Sıradaki adım:** —

## 2026-11-28 — Ödül hesabındaki kritik hata düzeltildi (Seray bulmuş)

- **Ne yapıldı:** Seray, ortam kodunu inceleyip kritik bir hata buldu: ödül = kazanç (son test − ön test) −
  maliyet olması gerekirken, son test puanı **hiç hesaplanmıyordu** (ön testle aynı kabul ediliyordu, kazanç
  her zaman ~0 çıkıyordu); ayrıca ipucu/çözümlü örnek/konu anlatımı eylemleri simülatöre (`teach()`) hiç
  iletilmiyordu, yani öğrenciye bir şey öğretmiyordu. Bu yüzden baseline'lar karşılaştırılamaz, PPO da
  öğretmeyi değil oturumu erken bitirmeyi öğrenirdi. 15 Kasım'daki önceki düzeltme bunu kapsamıyordu.
  `StudentModel` arayüzüne `teach()` ve `expected_test_score()` eklendi; `reset()`'te ön test beceri başına
  simülatörden hesaplanıyor, oturum bitiminde aynı fonksiyon son test için tekrar çağrılıyor, her öğretim
  eylemi artık `teach()`'e iletiliyor.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`. 7 yeni test (`tests/test_fraction_tutor_env.py`).
  Toplam 58 test geçiyor (1 skip, gerçek Ollama bağlantısı gerektiren test). Gerçek Simülatör A ile canlı
  doğrulandı: 60 adımlık bir oturumda ön test [0,71 ort.], son test 0,809, net ödül +0,227 (önceden hep ~0
  çıkardı). `Gereksinimler_FR_NFR_v4.md` ve `Mimari_Tasarim_v2.md` güncellendi.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray — artık baseline'ları (sabit müfredat, rastgele, kural tabanlı) bu ortamla
  çalıştırabilir, anlamlı bir kazanç sinyali var.
- **Sıradaki adım:** Seray'ın baseline'ları çalıştırması; Simülatör B/C de `teach()`/`expected_test_score()`
  arayüzünü uygulamalı.

## 2026-11-28 — Gözlem blokları Karar Dokümanı'nın beceri-bazlı tasarımına göre düzeltildi

- **Ne yapıldı:** Hocaya sunum hazırlığı sırasında gözlem tablosu Zeynep'in Karar Dokümanı'yla (117 boyut)
  satır satır karşılaştırıldı; 4 blokta hata bulundu — ön test puanı, son N cevap, eylem sayaçları ve "son
  alıştırmadan bu yana" sayacı **yanlışlıkla global/basitleştirilmiş** kodlanmıştı, Karar Dokümanı'nın
  istediği **beceri bazlı** (6 ayrı değer) tasarım yerine. Bu benim kodlama hatamdı, Zeynep'in veya
  Elifnaz'ın belgesinin hatası değil — Elifnaz henüz yalnızca toplam boyut sayısını (143) vermişti, detaylı
  tasarım zaten Zeynep'in dokümanındaydı ve ben ona tam sadık kalmamıştım.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py` (4 blok yeniden yazıldı: `pretest_scores` artık
  6 boyutlu, `_encode_last_n_answers` beceri-bazlı skaler geçmişe çevrildi, eylem sayaçları yalnızca 4
  öğretim eylemini sayıyor, `_steps_since_last_exercise` artık 6 boyutlu dizi). 4 yeni test eklendi
  (`tests/test_fraction_tutor_env.py`). Toplam 44/44 test geçiyor. Yeni toplam: 117 gerçek + 26 rezerve = 143.
  `Gereksinimler_FR_NFR_v4.md` (v8), `Mimari_Tasarim_v2.md` (v6) güncellendi.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Elifnaz (formal tanım belgesi artık 117'lik sağlam bir taban üzerine 26 ek boyut
  eklemek üzere kurgulanabilir, baştan tasarlamasına gerek yok).
- **Sıradaki adım:** Elifnaz'ın formal tanım belgesi gelince rezerve 26 boyutu doldurmak.

## 2026-11-25 — Açık nokta listesi (13 madde) gözden geçirildi, bazıları karara bağlandı

- **Ne yapıldı:** FR/NFR ve mimari belgelerindeki "hocaya sorulacaklar" listesindeki 13 madde tek tek
  incelendi: hangilerinin zaten Karar Dokümanı/onaylı metinde cevabı olduğu (N=3, yanılgı sınıfı=3+diğer,
  H=60, RAG, S1→S3, son test uzunluğu — hocaya yalnızca bilgi verilecek), hangilerinin ekip tarafından şimdi
  karara bağlanabileceği, hangilerinin gerçekten hocadan yeni karar beklediği ayrıştırıldı.
- **Sonuç / dosyalar:** `Gereksinimler_FR_NFR_v4.md` (v7), `Mimari_Tasarim_v2.md` (v5), kök `README.md`
  (NFR-13 kararı gereği kurulum adımları eklendi).
- **Kararlar / açık noktalar:**
  - **Ekip kararı:** Ayrıcalıklı öğretmen (kâhin) baseline değil, Adv formülüne girmez. NFR-13: README
    zorunlu, Docker isteğe bağlı. 2. dönem WBS paketleri GP-1'de taslak kalır.
  - **Hâlâ hocaya sorulacak:** eylem maliyetleri/λ, maske eşiği (0,6) + tanımlanmamış "iki güvenlik kuralı"
    (henüz netleşmedi, ayrıca ele alınacak), BKT izleyicisi tasarımının onayı, içerik/arayüz dili.
- **Kimi etkiliyor:** —
- **Sıradaki adım:** Maske eşiğine eklenecek güvenlik kurallarının netleştirilmesi; hocayla görüşmede bu
  4 maddenin cevaplanması.

## 2026-11-25 — Simülatör A'nın gerçek BKT parametreleri politika izleyicisine bağlandı

- **Ne yapıldı:** `bkt_tracker.py`'deki politika tarafı izleyici, varsayılan olarak hâlâ yer tutucu
  uniform parametreleri (L0=0,3 hepsi) kullanıyordu; Seray'ın WBS 6.1'de ASSISTments'tan fitlediği gerçek
  `ASSISTMENTS_BKT_PARAMS` değerleriyle bağlı değildi. `simulator_a_bkt.py`'ye `make_env()` yardımcı
  fonksiyonu eklendi (Simülatör A + gerçek parametrelerle izleyici birlikte kurulur); Seray'ın
  `test_works_inside_env` testi bunu kullanacak şekilde güncellendi.
- **Sonuç / dosyalar:** `src/core/simulator_a_bkt.py` (`make_env`), `tests/test_simulator_a_bkt.py`
  (güncellendi + 1 yeni test). Toplam 40/40 test geçiyor.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Seray (kendi testi `make_env()` kullanacak şekilde değişti, davranışı aynı kaldı).
- **Sıradaki adım:** Simülatör B/C hazır olunca benzer bir `make_env()` eklenmesi gerekecek.

## 2026-11-25 — Gözlemde "son eylem" eksikliği düzeltildi (WBS 7.1)

- **Ne yapıldı:** Seray, onaylı TÜBİTAK metninin (Yöntem §2.1: "genel düzeyde son eylem... kullanılacaktır")
  gerektirdiği "son eylem" bilgisinin ortamda yalnızca maskeleme için tutulduğunu, gözleme hiç
  eklenmediğini fark etti. `fraction_tutor_env.py`'de son eylem türü (7: 6 eylem + "bitir") ve
  hedeflediği beceri (6) artık 143 boyutun rezerve kısmından kullanılarak gözleme ekleniyor.
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py` (`_encode_last_action`), 3 yeni test
  (`tests/test_fraction_tutor_env.py`). Toplam 39/39 test geçiyor (Seray'ın Simülatör A testleri dahil).
  `doc/semester-1/Gereksinimler_FR_NFR_v4.md` (v6) ve `doc/architecture/Mimari_Tasarim_v2.md` (v4) güncellendi.
- **Kararlar / açık noktalar:** —
- **Kimi etkiliyor:** Elifnaz'ın formal RL tanım belgesi (gözlem 143 boyutun bu alt kırılımını da içermeli).
- **Sıradaki adım:** Elifnaz'ın formal tanım belgesi gelince gözlemdeki geri kalan ~12 rezerve boyutu
  doldurmak.

## 2026-11-24/25 — Ortam iskeleti, BKT izleyicisi, FR/NFR ve mimari tamamlandı (WBS 4.1, 4.3, 7.1)

- **Ne yapıldı:**
  - Gymnasium ortam iskeleti: `Discrete(37)` eylem, `Box(143,)` gözlem, H=60, "bitir" ilk 6 adımda maskeli,
    λ=0,003 maliyet katsayısı.
  - Eylem maskeleri uygulandı: ön koşul (BKT izleyici eşiği 0,6), yanılgı geri bildirimi, tekrarlayan
    konu anlatımı. Havuz tükenmesi maskesi WBS 5.2 bekliyor.
  - Politika tarafı BKT izleyicisi (FR-34) ayrı modülde (`bkt_tracker.py`): yalnızca gözlenen cevaplardan
    hesaplıyor, simülatör iç durumuna erişmiyor (hangi simülatör olursa olsun aynı şekilde çalışır).
  - Gizli durumun gözleme/`info`'ya asla sızmadığını doğrulayan birim testleri yazıldı.
  - FR/NFR izlenebilirlik tablosu (4.1) ve mimari/ödünleşim belgesi (4.3) bitirildi; FR-38, FR-39 kabul
    edildi olarak işaretlendi, BKT-PFA karışımı FR-24/FR-27 kabul kriterine eklendi.
  - **FR-22 ödülü hoca tarafından onaylandı** (24 Kasım, danışman görüşmesi) — belgelere işlendi.
  - GP-1 v5 iş planındaki "five baselines"→"three" ve DQN düzeltmesi için bul-değiştir notu hazırlandı
    (gerçek docx Zeynep'te olduğu için metinden düzenlenemedi, Zeynep'e iletildi).
- **Sonuç / dosyalar:** `src/core/fraction_tutor_env.py`, `src/core/bkt_tracker.py`,
  `tests/test_fraction_tutor_env.py`, `tests/test_bkt_tracker.py`,
  `doc/semester-1/Gereksinimler_FR_NFR_v4.md`, `doc/architecture/Mimari_Tasarim_v2.md`,
  `doc/semester-1/GP1_v5_duzeltmeleri.md`.
- **Kararlar / açık noktalar:** Hâlâ hoca/ekip onayı bekleyenler: ayrıcalıklı öğretmen (kâhin) statüsü,
  S1→S3 ön koşul oku, NFR-13 (Docker+README), içerik/arayüz dili, 2. dönem WBS paketleri (D2-11–14),
  son cevap penceresi N (3 mü 5 mi), yanılgı sözlüğü sınıf sayısı, eylem maliyeti ölçeği/λ.
- **Kimi etkiliyor:** Zeynep (GP-1 v5 düzeltmesini uygulaması gerekiyor), Elifnaz (formal RL tanım
  belgesi 143 boyutun kesin kırılımını belirleyecek).
- **Sıradaki adım:** Yukarıdaki açık maddeler hocayla netleşince belgeleri güncellemek; soru
  havuzu/SQLite şeması Seray'ın WBS 5.2 işi bitince ele alınacak.
