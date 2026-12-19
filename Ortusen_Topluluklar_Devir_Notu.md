# Örtüşen Topluluklar: Devir Notu

**Kod:** `src/overlap_analysis.py` · **Not defteri:** `Ortusen_Topluluklar_Analizi.ipynb` · **Boru hattı:** `python main.py --steps ortusme`

Bu bölümün girdileri:
- `community_membership.csv` ve `community_fandom_labels.csv` (Louvain bölümü)
- `intercommunity_louvain_rates.csv` (topluluklar arası etkileşim bölümü)
- `centrality_results.csv` (merkeziyet bölümü)

Bu dosyalar hazır olduğu sürece adım yaklaşık 5 saniyede çalışır.

## Ne yapıldı, neden?

Louvain her kullanıcıyı tek bir topluluğa koyar. Örtüşmeyi görmek için üç yol izlendi:

1. **CPM, k = 3 ve k = 4 (Hafta 11):** Dersteki örtüşen topluluk yöntemi.
2. **Louvain'den türetilen örtüşme:** Kullanıcının Gdir'deki bağ ağırlığının (|duygu skoru| toplamı) en az %25'i bir büyük topluluğa gidiyorsa, kullanıcı o topluluğun da üyesi sayılır. İki veya daha fazla topluluk eşiği geçiyorsa kullanıcı **örtüşen** kullanıcıdır. Örtüşen kullanıcılar ikiye ayrılır:
   - **örtüşen üye:** kendisi de bir Louvain topluluğunun üyesi
   - **dış köprü:** hiçbir büyük topluluğun üyesi değil
3. **İçerik örtüşmesi:** Ağda örtüşenlerin yorumlarında 2 veya daha fazla fandom anıp anmadığı.

Karşılaştırmalar yalnızca büyük topluluklarda **en az 2 farklı komşusu olan** 547 kullanıcı arasında yapıldı (133 örtüşen, 414 tek topluluklu). Tek komşulu kullanıcılar zaten örtüşemez; onları da alsaydık fark kısmen tanım gereği çıkardı.

## Sonuçlar

| Bulgu | Rakam |
|---|---|
| CPM k = 3 kapsaması | Gdir %4.9 (61 topluluk, 23 örtüşen kullanıcı) · Gpos %1.4 (örtüşen yok) · Gneg %4.0 |
| Üçgen sayısı | Gdir 213 · Gpos 12 · Gneg 104 |
| CPM k = 4 | Gdir'de 13 kullanıcı; Gpos ve Gneg'de hiç kimse |
| Louvain'den türetilen örtüşen kullanıcı | 133 (70 örtüşen üye, 63 dış köprü); eşiğe duyarlı: %20–33 aralığında 95–168 |
| En güçlü örtüşen çift | 9 ↔ 17 NewJeans/HYBE: 19 ortak kullanıcı (ikinci çift 7); iki yönde de çatışma. Her eşikte birinci. |
| Etkileşimlerin negatif oranı | örtüşen %63.7 · diğerleri %55.3 (Wilson aralıkları ayrı) |
| Örtüşen üyelerin yazdığı yanıtlar | kendi topluluğuna %30 negatif, %56 pozitif · diğer topluluğa %80 negatif, %6 pozitif (eşik %20–40 arasında diğer topluluğa %78–85 negatif) |
| Merkeziyet (ağın en üst %10'unda olma oranı, örtüşen / diğer) | out-degree %39 / %32 (p = 0.019) · betweenness %26 / %27 (fark yok) · in-degree %29 / %45 · PageRank %20 / %40 |
| 2+ fandom anma oranı | örtüşen %41 · diğerleri %49 (Fisher p = 0.22; hipotez desteklenmedi) |

## Rapor için hazır cümleler

- "Ders kapsamındaki örtüşen topluluk yöntemi CPM, yanıt ağının ağaç benzeri yapısı nedeniyle uygulanabilir değildir. Gpos'ta yalnızca 12 üçgen bulunur. Gdir'de CPM (k = 3) kullanıcıların yalnızca %4.9'unu bir topluluğa atayabilmiştir."
- "Örtüşme, Louvain topluluklarından bağ dağılımıyla türetilmiştir. 133 kullanıcının yanıt bağları iki veya daha fazla büyük topluluğa dağılmaktadır. Bu örtüşme en çok, birbirine karşı çatışma ilişkisi gösteren iki NewJeans/HYBE topluluğu arasında yoğunlaşmaktadır."
- "Örtüşen kullanıcılar ağın merkezinde değildir: betweenness'ları diğer kullanıcılardan farklı değildir ve daha az yanıt alırlar. Başka toplulukların tartışmasına giren çevredeki aktif yazarlardır."
- "Örtüşen kullanıcılar iki topluluğa ortak aidiyet taşımaz. Kendi topluluklarına yazdıkları yanıtların %30'u, bağlandıkları diğer topluluğa yazdıklarının ise %80'i negatiftir. Topluluklar arası köprüler arabulucu değil, taraf tutan tartışmacılardır."
- "Birden fazla fandomu anan kullanıcıların köprü kurduğu hipotezi desteklenmemiştir."

## Sınırlılıklar

- Örtüşen kullanıcıların medyan komşu sayısı 2'dir. Sonuçlar bu yüzden kullanıcı düzeyinde değil, havuzlanmış oranlarla verildi.
- %25 eşiği keyfîdir ve örtüşen kullanıcı sayısı eşiğe duyarlıdır (`overlap_threshold_sensitivity.csv`). Rapor rakamlardan çok eşikten bağımsız nitel sonuçlara (9 ↔ 17 yoğunlaşması, taraf tutma) dayanmalı.
- Fandom anma bilgisi anahtar kelime eşleşmesinden gelir. Bir grubun adını anmak o grubun hayranı olmak anlamına gelmez.

## Çıktılar

- **Tablolar:** `outputs/tables/` altında `overlap_*.csv` dosyaları
  - `overlap_cpm_summary.csv`, `overlap_cpm_vs_louvain.csv`
  - `overlap_users.csv`, `overlap_threshold_sensitivity.csv`
  - `overlap_cover_membership.csv`, `overlap_cover_summary.csv`, `overlap_pairs.csv`
  - `overlap_interaction_sentiment.csv`, `overlap_reply_side_sentiment.csv`
  - `overlap_centrality_comparison.csv`, `overlap_content_vs_network.csv`
- **Grafikler:** `outputs/figures/` altında `ortusme_cpm_kapsama.png`, `ortusme_topluluk_ag.png`, `ortusme_kopru_profili.png`
- **Gizlilik:** Tablolarda yalnızca anonim `u_...` kimlikleri var; yorum metni yok.
