# Ağ Topolojisi ve Gerçek Dünya Ağı Değerlendirmesi: Devir Notu

**Kod:** `src/advanced_network_analysis.py` · **Not defteri:** `Ag_Topolojisi_ve_Gercek_Dunya_Analizi.ipynb` · **Boru hattı:** `python main.py --steps topoloji` (yaklaşık 7 dakika; `--quick` ile yaklaşık 1,5 dakika) · **Testler:** `python -m pytest tests -q`

Bu bölüm dört soruyu inceler: derece dağılımı ve güç kanunu, küçük dünya, k-core, gerçek dünya ağı değerlendirmesi.

**Önceki bölümlere dokunulmadı:**
- Gdir, Gpos ve Gneg ağ inşası bölümündeki gibi kurulur.
- Bu bölüm yalnızca şu dosyaları **okur**: `centrality_results.csv`, `nodes.csv`, `community_membership.csv`, `fandom_assortativity.csv`.
- Mevcut hiçbir tablonun üzerine yazmaz. Yazdığı dosyalar `topology_*.csv` ve `topoloji_*.png` adlıdır.
- Tam `main.py` çalıştırmasından sonra önceki 38 tablo ve 5 GEXF dosyası bayt bayt aynıdır.

## Yöntem (kısa)

| Konu | Ne yapıldı |
|---|---|
| Hangi ağ | Derece analizi yönlü ağda (giriş, çıkış, toplam). Yol, kümelenme ve k-core **yönsüz basit izdüşümün** en büyük bileşeninde. Yönlü ağda en büyük güçlü bileşen yalnızca 71 düğüm (Gdir); sıralı çiftlerin %0.13'ü arasında yönlü yol var, bu yüzden yönlü ortalama yol tanımsız kalır. Yönlü erişilebilirlik ayrıca raporlandı. |
| Ağırlık | Topolojide kullanılmadı (yol = adım sayısı). Ağırlık bir yoğunluktur, uzaklık değil. Gneg'in ağırlığı W⁻ = \|skor\| olduğu için negatif ağırlık sorunu yok. Ağırlığa yalnızca güç (strength) heterojenliğinde bakıldı. |
| Güç kanunu | Clauset–Shalizi–Newman (2009). Kesikli güç kanunu için xmin, KS mesafesini en küçük yapan değer (kuyrukta en az 50 gözlem); α en çok olabilirlikle. Uyum iyiliği 200 örnekli yarı-parametrik bootstrap ile; p < 0.1 ise reddedilir. Log-normal, üstel ve kesik güç kanunu ile olabilirlik oranı (Vuong) testi yapıldı. Paket: `powerlaw` 2.0.0. |
| Rastgele ağlar | Hepsi gerçek ağın en büyük bileşeniyle aynı n ve m'de, bağlı; her biri 20 örnek, tohum 42. **ER (bağlı):** rastgele Prüfer ağacı + m − n + 1 rastgele kenar; ⟨k⟩ ≈ 2'de G(n, m) bağlı çıkmadığı için bu varyant seçildi. **Konfigürasyon (bağlı):** `connected_double_edge_swap`, kenar başına 10 değiş-tokuş; derece dizisi birebir korunur. **Watts–Strogatz:** ⟨k⟩ ≈ 2 olduğundan k = 2 halka kafesinde C = 0; WS ve ω tanımsız olduğu için **uygulanmadı**. Karşılıklılık, yönlü configuration modeliyle karşılaştırıldı. |
| Küçük dünya kararı | σ = (C/C_r)/(L/L_r) raporlandı, ama karar σ'ya bırakılmadı. Seyrek ağda C_r ≈ 0 olduğundan σ şişer. Koşul: λ ≤ 1.5 **ve** γ ≥ 3 **ve** transitivity ≥ 0.05. |

## Sonuçlar

### 1. Derece dağılımı ve güç kanunu

| | Gdir | Gpos | Gneg |
|---|---|---|---|
| En yüksek giriş derecesi (ortalama) | 103 (1.08) | 41 (0.81) | 75 (0.99) |
| Hiç yanıt almayan kullanıcı | %62 | %60 | %60 |
| Giriş derecelerinin ilk %1'deki payı | %28 | %22 | %24 |
| κ = ⟨k²⟩/⟨k⟩² giriş (Poisson'da) | 13.6 (1.9) | 8.5 (2.2) | 10.3 (2.0) |
| Toplam derece: xmin, α | 1, 2.28 | 1, 2.64 | 1, 2.34 |
| Bootstrap p (toplam) | 0.74 | 0.985 | 0.265 |
| Log-normale karşı (toplam) | **log-normal daha iyi** (R = −3.0, p = 0.003) | ayırt edilemiyor (p = 0.40) | **log-normal daha iyi** (R = −2.4, p = 0.018) |
| Kesik güç kanununa karşı (toplam) | **kesik daha iyi** (p < 0.001) | ayırt edilemiyor | **kesik daha iyi** (p < 0.001) |
| Üstele karşı | güç kanunu daha iyi (9 dizinin hepsinde p < 0.001) | | |
| Gözlenen kuyruk aralığı | 2.0 onluk | 1.6 onluk | 1.9 onluk |

9 dizinin (3 ağ × giriş/çıkış/toplam) karar dağılımı:
- **Güç kanunu reddedildi:** Gneg giriş (bootstrap p = 0.055).
- **Bir alternatif daha iyi:** Gdir giriş, Gdir toplam, Gpos çıkış, Gneg toplam.
- **Reddedilmedi ama log-normalden ayırt edilemiyor:** kalan 4 dizi.
- **Güç kanunu en iyi model:** hiçbiri.

**Sonuç: "Scale-free" denemez.** Doğru ifade: "Derece dağılımları ağır kuyruklu ve güçlü biçimde heterojen; hub'lar çok yanıt alan ana yorum sahipleri. Güç kanunu verilere en iyi uyan model değil."

### 2. Küçük dünya

En büyük bileşen için değerler. Rastgele ağ sütunları 20 örneğin ortalamasıdır.

| | Gdir (n=3103, m=3683) | Gpos (402, 409) | Gneg (1057, 1179) |
|---|---|---|---|
| L gerçek / ER / konfig | 9.35 / 11.87 / 5.56 | 9.60 / 16.27 / 6.03 | 7.08 / 11.98 / 5.08 |
| Çap gerçek / ER / konfig | 28 / 27.0 / 15.7 | 23 / 40.5 / 15.2 | 21 / 28.6 / 13.9 |
| Transitivity gerçek / ER / konfig | 0.0067 / 0.0003 / 0.0053 | 0.0041 / 0.0005 / 0.0011 | 0.0016 / 0.0007 / **0.0066** |
| Ortalama C gerçek | 0.0102 | 0.0059 | 0.0029 |
| Üçgen (en büyük bileşen) | 94 | 4 | 7 |
| Yerel kümelenmesi 0 olan düğüm | %96 | %98 | %98 |
| Döngü sayısı m − n + 1 | 581 | 8 | 123 |
| σ (transitivity): ER'ye / konfig'e göre | 31.2 / 0.75 | 14.2 / 2.28 | 3.8 / 0.18 |

**Sonuç: Hiçbir ağ küçük dünya değil.**
- **Yollar:** ER'ye göre kısa, çünkü hub'lar yolları kısaltıyor. Ama aynı derece dizisine sahip rastgele ağa göre %39–68 daha uzun: video ve yorum dizileri birbirine az sayıda kullanıcıyla bağlı.
- **Kümelenme:** Mutlak olarak çok düşük; ağ neredeyse bir ağaç. Gpos'un en büyük bileşeni 4 üçgenli bir ağaç.
- **σ'nun yanıltıcılığı:** ER'ye göre σ > 1 çıkıyor, ama bu C_r'nin neredeyse sıfır olmasından kaynaklanan bir yapaylık. Rapora "σ > 1, ağ küçük dünyadır" diye **yazılmamalı**.
- **Yönlü bakış:** Sıralı çiftlerin yalnızca %0.13'ü arasında yönlü yol var. Bilgi yayılımı anlamında küçük dünya yorumu yapılamaz.

### 3. k-core

| | Gdir | Gpos | Gneg |
|---|---|---|---|
| Kabuk büyüklükleri k = 1/2/3/4 | 4454 / 942 / 156 / 34 | 1967 / 104 | 3091 / 488 / 60 |
| En büyük k (en büyük bileşende) | 4 | 2 | 2 |
| En büyük k (konfig / ER ortalaması) | 3.95 / 2.0 | 2.0 / 2.0 | 3.3 / 2.0 |
| 2-core payı, en büyük bileşen: gerçek / konfig | %25.4 / %19.8 | %9.0 / %6.1 | %19.4 / %13.9 |

- **k-core sınırlı bilgi veriyor:** Ağ ağaç benzeri ve kullanıcıların %80'i 1-kabukta.
- **En iç çekirdek rastgele ağda da çıkıyor:** Derece korunan rastgele ağ da aynı en büyük k'yı veriyor (Gdir'de 4). En iç çekirdek hub'ların derece dağılımıyla açıklanıyor; ayrı bir "çekirdek grup" kanıtı değil.
- **2-core rastgeleden %28–46 büyük:** Gerçek ağda biraz daha fazla karşılıklı/döngüsel tartışma var.
- **Gneg'in 3-core'u (60 kişi)** en büyük bileşende değil, ikinci ve üçüncü video bileşenlerinde.
- **Çekirdek ile çevre:** Gdir'in 4-core kullanıcılarının medyan komşu sayısı 10.5, çevrenin 1 (Mann–Whitney p < 0.001). PageRank, betweenness, closeness ve giriş/çıkış derecesinde de çekirdek çok daha yüksek (`topology_kcore_core_vs_periphery.csv`, `topology_kcore_top_centrality.csv`).
- **En merkezî kullanıcılar 2-core'da:** Gdir'de her merkeziyet ölçüsünde ilk %1'deki 56 kullanıcının %88–98'i 2-core'da; tüm ağda bu oran %20. Merkezî kullanıcılar döngülü tartışmaların içinde. Ama en iç çekirdekte (k = 4) PageRank'te ilk %1'in yalnızca %9'u var; en çok yanıt alanlar çoğunlukla yıldızların merkezi, çekirdeğin değil.
- **Topluluklar:** Gdir'in 34 kişilik 4-core'u yalnızca 2 Gdir-Louvain topluluğuna dağılıyor. Gpos topluluklarında bu kişilerin 13'ü BTS (ARMY), 13'ü NewJeans/HYBE etiketli topluluklarda. Yorumlarının %51'i tek videoda. Çekirdek, ağı bütünüyle bağlayan bir merkez değil; birkaç yoğun dizinin içi.

### 4. Gerçek dünya ağı değerlendirmesi

**(A) Veri kaynağı.** Yalnızca dosyadan doğrulanabilenler (`topology_data_provenance.csv`):
- **YouTube biçimi:** 13 387 kaydın %93.7'si YouTube yorum kimliği biçiminde (`yt_comment:<11 karakterli video>:Ug…`; yanıtlar `<üst>.<yanıt>`). Bu, YouTube'dan toplanmış veriyle uyumlu.
- **Toplama belgesi yok:** Projede toplama betiği veya API belgesi yok. "YouTube Data API ile toplandı" ifadesi bu klasörden **doğrulanamaz**.
- **844 yanıt yerel anahtarlı** (`local_reply:<hash>`, %7.6, 8 video):
  - Üst yorumları YouTube kimlikli; zaman damgası ve beğenileri var.
  - Bu videolardaki tüm yanıtlar yerel anahtarlı; büyük olasılıkla farklı bir toplama yolu kullanılmış.
  - **Duyarlılık:** Bu kayıtlar çıkarılınca en büyük bileşen ve tüm topoloji ölçüleri birebir aynı kalıyor (`topology_sensitivity_local_replies.csv`).
- **Kullanıcılar:** 5 677 kullanıcının hepsi `u_<20 hex>` biçiminde anonim. Rapor ve sunuma gerçek ad veya kanal kimliği konmamalı.
- **Örnekleme yanlılığı:** Ana yorumların hepsi K-pop anahtar kelimesiyle seçilmiş; ağ bu yorumların altındaki yanıt dizilerinden oluşuyor.
  - Diziler tam alınmış: bir ana yoruma 196 yanıta kadar var.
  - Yanıtların %97.5'inin hedefi üst yorumun sahibi.
- **Video yoğunlaşması:** 56 video var; satırların %34'ü tek videodan, %54'ü ilk 5 videodan.
- **Tarih aralığı:** 2017-10 ile 2026-11 arası.
- **Spam:** URL içeren yorum yok; aynı kullanıcının tekrar eden 20+ karakterlik metni 50 tane.
- **Bot:** Bot tespiti yapılamaz, veride bunun için bilgi yok.
- **Duygu etiketleri:** Model çıktısıdır (medyan güven 0.75).

**(B) 12 özellik.** Tablo `topology_realworld_properties.csv` dosyasında; her satırda değer, rastgele referans ve hüküm var.

| Özellik | Hüküm |
|---|---|
| 1 Seyreklik | Evet (yoğunluk 10⁻⁴ düzeyinde) |
| 2 Derece dağılımı | Ağır kuyruklu, güç kanunu değil |
| 3 Heterojenlik | Yüksek (κ Poisson'un 3–7 katı) |
| 4 Hub | Var (en çok 103 farklı yanıtlayan) |
| 5 Kümelenme | ER'den yüksek, mutlak olarak çok düşük. Gneg'de derece korunan rastgeleden düşük. |
| 6 Ortalama yol | ER'den kısa, derece korunan rastgeleden %39–68 uzun |
| 7 Çap | Derece korunan rastgelenin 1.5–1.8 katı |
| 8 Bileşenler | Parçalı: 449–501 bileşen; en büyüğü Gdir'de %56, Gpos'ta %19 |
| 9 Topluluk yapısı | Q = 0.86–0.89, ama rastgele ağlar da 0.82–0.88 veriyor (fark +0.003…+0.06) |
| 10 Homofili / assortativity | Derece r = −0.25 / −0.47 / −0.33; derece korunan rastgeleden de daha disassortatif. Fandom r = 0.66–0.71, ama video korunan rastgele ağda bile 0.49–0.55. |
| 11 Yönlü yapı | Karşılıklılık 0.017–0.039; yönlü rastgelede yaklaşık 0.0001. Yönlü döngü çok az. |
| 12 Pozitif / negatif | Yanıtların %55.2'si negatif, %22.4'ü pozitif, %22.4'ü nötr |

**Topluluklar ve videolar** (`topology_video_concentration.csv`):
- Gdir Louvain topluluklarında (10+ üyeli, 64 topluluk) topluluk içi yanıtların medyan %98'i tek videodan geliyor; toplulukların %45'i tamamen tek videoda.
- 5. üyenin Gpos topluluklarında (41 topluluk) bu oran medyan %100, tek videoda kalanlar %61.

**Yedi soruya yanıt:**
1. **Veri gerçek mi?** Kimlik biçimleri YouTube verisiyle uyumlu, ama toplama yöntemi belgelenmemiş. 844 yerel anahtarlı yanıt var ve sonuçları etkilemiyor.
2. **Gerçek dünya ağı özellikleri var mı?**
   - **Var:** seyreklik, heterojenlik, hub'lar, rastgeleden yüksek karşılıklılık.
   - **Yok:** yüksek kümelenme, küçük dünya, dev bileşen.
3. **Scale-free mı?** Hayır.
4. **Küçük dünya mı?** Hayır.
5. **Rastgeleden farkı ne?** Derece korunan rastgele ağa göre:
   - daha uzun yollar,
   - daha güçlü disassortativity,
   - çok daha yüksek karşılıklılık,
   - biraz daha büyük 2-core,
   - biraz daha yüksek Q.
6. **Topluluklar ne kadar güvenilir?** Yüksek modülerlik büyük ölçüde seyrek, ağaç benzeri yapıdan geliyor. Topluluklar çoğunlukla tek bir videonun yorum dizileri. **Kalıcı fandom grupları olarak tanımlamak için yeterli kanıt yok.**
7. **Doğru tanım:** "Video adalarına bölünmüş, kısa ve ağaç benzeri yanıt dizilerinden oluşan, ana yorum sahiplerinin hub olduğu, seyrek ve negatif ağırlıklı bir etkileşim ağı."

## Rapor için hazır cümleler

- "Derece dağılımları ağır kuyruklu ve heterojendir (Gdir giriş derecesinde κ = 13.6; Poisson beklentisi 1.9). Clauset vd. (2009) yöntemiyle yapılan testte üstel dağılım tüm dizilerde reddedilmiştir. Ancak toplam derecede log-normal ve kesik güç kanunu, güç kanunundan anlamlı biçimde daha iyi uyum sağlamaktadır. Bu nedenle ağ ölçekten bağımsız (scale-free) olarak nitelendirilmemiştir."
- "Ağ küçük dünya özelliği göstermemektedir. Ortalama en kısa yol Erdős–Rényi ağına göre kısa (9.35'e karşı 11.87), ancak aynı derece dizisine sahip rastgele ağa göre %68 daha uzundur. Kümelenme ise mutlak olarak çok düşüktür (transitivity 0.007, en büyük bileşende 94 üçgen). ER'ye göre hesaplanan σ ≈ 31 değeri, seyrek ağlarda C_r ≈ 0 olmasından kaynaklanan bir yapaylıktır."
- "Watts–Strogatz modeli ortalama derece ≈ 2 olduğu için uygulanamamıştır: k = 2 halka kafesinde kümelenme sıfırdır."
- "Louvain modülerliği yüksektir (Q = 0.88), ancak aynı düğüm ve kenar sayısına sahip rastgele ağlar da Q ≈ 0.82 vermektedir. Topluluk içi yanıtların medyan %98'i tek bir videodan gelmektedir. Topluluklar bu nedenle kalıcı fandom grupları değil, büyük ölçüde video yorum dizileri olarak yorumlanmalıdır."

## Çıktılar

**Tablolar** (`outputs/tables/`):

| Dosya | İçerik |
|---|---|
| `topology_node_degrees.csv` | Düğüm başına giriş, çıkış ve toplam derece ile güç |
| `topology_degree_distribution.csv` | k, adet, P(k), CCDF (ağ × giriş/çıkış/toplam) |
| `topology_degree_heterogeneity.csv` | Ortalama, medyan, en büyük, CV, κ, Gini, sıfır payı, ilk %1 payı |
| `topology_powerlaw.csv` | xmin, α, kuyruk, KS D, bootstrap p, olabilirlik oranı testleri, hüküm |
| `topology_smallworld_real.csv` | Gerçek ağ: L, çap, C, transitivity, üçgen, döngü sayısı, yönlü erişilebilirlik, karşılıklılık |
| `topology_random_comparison.csv` | Model × ölçü: gerçek değer, rastgele ortalama, sd, min, maks, z, oran |
| `topology_random_samples.csv` | Rastgele ağ örneklerinin tek tek değerleri |
| `topology_smallworld_index.csv` | γ, λ, σ, hüküm; WS'nin neden uygulanmadığı |
| `topology_kcore_nodes.csv`, `topology_kcore_distribution.csv`, `topology_kcore_profile.csv` | Core numaraları, kabuk dağılımı, kabuk başına profil |
| `topology_kcore_core_vs_periphery.csv`, `topology_kcore_top_centrality.csv`, `topology_kcore_top_users.csv` | Çekirdek–çevre karşılaştırması ve çekirdek kullanıcılar |
| `topology_data_provenance.csv`, `topology_sensitivity_local_replies.csv` | Veri kaynağı kontrolleri ve yerel kayıt duyarlılığı |
| `topology_realworld_properties.csv`, `topology_video_concentration.csv` | 12 özellik tablosu ve toplulukların video yoğunlaşması |

**Grafikler** (`outputs/figures/`; projede grafikler bu klasörde tutulduğu için `graphs/` yerine burası kullanıldı):
- `topoloji_derece_dagilimi.png`
- `topoloji_guc_kanunu.png`
- `topoloji_kucuk_dunya.png`
- `topoloji_gercek_vs_rastgele.png`
- `topoloji_kcore.png`

## Sınırlılıklar

- **Rastgele örnek sayısı:** Model başına 20 örnek var. z ve aralıklar bu örneklerden hesaplandı. Bootstrap p'nin hassasiyeti yaklaşık ±0.03; karar eşiğine yakın tek değer Gneg giriş derecesi (p = 0.055).
- **xmin araması:** Kuyrukta en az 50 gözlem kalan adaylarla sınırlandı. Clauset tüm değerleri tarar; çok küçük kuyruklarda α kararsızlaştığı için bu sınır konuldu.
- **Yönsüz izdüşüm:** Yol, kümelenme ve k-core yönsüz izdüşümde hesaplandı. Yönlü k-core (giriş/çıkış çekirdeği) hesaplanmadı.
- **Erişilemeyen bilgiler:** Bot ve spam tespiti, veri toplama yöntemi ve 844 yerel anahtarlı yanıtın kaynağı dosyadan doğrulanamaz.
- **Duygu etiketleri:** Model çıktısıdır; pozitif/negatif oranları modelin hatalarını taşır.
