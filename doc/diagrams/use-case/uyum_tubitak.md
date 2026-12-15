# Use case'lerin onaylı TÜBİTAK metniyle uyumu

*2 Aralık 2026 · Dayanak: onaylı 2209-A metni, özellikle Bölüm 2.7 "Sistem Kullanıcıları ve Araştırma Arayüzü".*

## Bölüm 2.7'de doğrudan geçenler

| Rol (metin) | Metindeki işlem | Use case |
|---|---|---|
| Öğrenci | Konu veya alt beceri seçme | UC-01 |
| Öğrenci | Karışık tanı testiyle zayıf becerileri belirleme | UC-02 |
| Öğrenci | Ön-test / öğretim / son-test oturumu, kendi ilerlemesini görme | UC-02, UC-03, UC-04 |
| Öğretmen/araştırmacı | Soru, ipucu ve konu anlatımı ekleme ve düzenleme | UC-08, UC-13 |
| Öğretmen/araştırmacı | Simülatör ve politika seçerek deney başlatma | UC-05, UC-18 |
| Öğretmen/araştırmacı | Çapraz matris sonuçlarını inceleme | UC-06 |
| İçerik denetçisi | Doğruluk, zorluk ve çeldirici-yanılgı eşlemesi incelemesi | UC-09 |
| İçerik denetçisi | Onaylama, gerekçeli reddetme, düzeltme isteme; kendi içeriğini onaylayamama | UC-10 |
| Yönetici | Kullanıcı hesapları ve rol atamaları | UC-11 |
| Yönetici | Kurallar ve sistem yapılandırması | UC-12 |
| Panel | Filtrelenebilir öğrenme eğrileri, transfer matrisi, oturum tekrar oynatımı | UC-06, UC-07 |

## Metinden türetilenler (2.7'de kullanıcı işlemi olarak sayılmıyor)

| Use case | Dayanak | Not |
|---|---|---|
| UC-14 Politika eğitme ve kaydetme | Yöntem: politika eğitimi | Deney başlatmanın alt işi olarak da gösterilebilir |
| UC-15 Simülatör kalibrasyonu | Yöntem: pyBKT kalibrasyonu ve doğrulama | Pratikte araştırma ekibi betikle yapıyor |
| UC-16 İçerik durumunu izleme | Taslak, onay bekliyor, onaylandı, reddedildi durumları | Ekran işlevi önerisi |
| UC-17 Otomatik içerik doğrulama | Madde alanları ve dört seçenek kuralı (Yöntem) | Otomatik doğrulama metinde kullanıcı işlevi olarak yok; FR-10 |
| UC-19 Sonuçları dışa aktarma | FR-29 | 2.7'de geçmiyor; isteğe bağlı uzantı |
| UC-20 Cevabı değerlendirme, gözlemi güncelleme | Gözlem vektörü tanımı | Sistem işlevi |
| UC-21 Kısa cevabı puanlama | Kısa cevap kanonikleştirme | Sistem işlevi |

## Kapsam notu

- Öğrenci rolü arayüzde demo; çekirdek deneylerde öğrenciler simülatörlerle temsil ediliyor.
- LLM öğrencisi yalnızca test simülatörü (UC-18).
- Metindeki ilk dönem MVP'si: BKT, Gymnasium ortamı, baseline'lar ve PPO.
