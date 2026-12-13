# Ağ İnşası ve Merkeziyet Analizi: Devir Notu

**Proje:** Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi (BLM4150)
**Bu bölümün sorumlusu:** Sosyal ağ inşası ve merkeziyet analizi
**Girdi:** `sentiment_results.csv` (duygu analizi ekibinin çıktısı, 13.387 yorum)
**Bu belge kimin için:** Rapor ve sunumu hazırlayacak arkadaşlar. Kod okumadan çalışabilmeniz için yazıldı.

---

## 1. Klasör yapısı (Drive: `SosyalAg_Final`)

| Yol | İçerik |
|---|---|
| `data/sentiment_results.csv` | Girdi verisi |
| `src/network_construction.py` | Düğüm/kenar inşası, self-loop ayrımı, W / W+ / W- ağırlıkları, Gdir / Gpos / Gneg, ağ metrikleri |
| `src/centrality_analysis.py` | Merkeziyet ölçütleri |
| `outputs/tables/edges.csv` | Tüm kenarlar (self-loop dahil, `is_self_loop` bayrağı ile) |
| `outputs/tables/network_stats.csv` | Ağ topolojisi metrikleri (3 ağ için) |
| `outputs/tables/centrality_results.csv` | Merkeziyet sonuçları (3 ağ için, kullanıcı bazlı) |
| `outputs/tables/nodes.csv` | Düğüm tablosu (5.678 kullanıcı) |
| `outputs/graphs/*.gexf` | Gephi için Gdir, Gpos, Gneg |
| `*.ipynb` | Çalıştırılan Colab not defteri |

Gizlilik: Kullanıcı kimlikleri anonimdir (`u_...`). `user_mapping.csv` bu klasörde yoktur ve rapora/sunuma gerçek kullanıcı adı ya da kanal kimliği konmamalıdır.

---

## 2. Ağ nasıl kuruldu

- **Düğüm:** Benzersiz YouTube kullanıcısı. Görevde `author_channel_id` yazıyor, veride bunun anonim karşılığı `user_id` kullanıldı.
- **Kenar yönü:** `Source` = yanıtı yazan kullanıcı, `Target` = yanıt verilen ana yorumun sahibi. YouTube'da yanıtların ebeveyni her zaman ana yorumdur, bu yüzden hedef ana yorum sahibidir. Yanıta yanıt zinciri YouTube'da düz göründüğü için ağda ayrı bir derinlik yoktur (sınırlılık).
- **Self-loop:** Kendi yorumuna yanıt yazma. `edges.csv`'de bayrakla tutulur, üç ağdan da çıkarılmıştır. Sayıları aşağıda.
- **Ağırlıklar:**
  - `W` = (Source, Target) çiftindeki yanıt sayısı (etkileşim hacmi). Nötr yanıtlar yalnızca `W`'ye girer.
  - `W+` = pozitif yanıtların |duygu skoru| toplamı.
  - `W-` = negatif yanıtların |duygu skoru| toplamı.
- **Üç ağ:**
  - **Gdir:** tüm yanıtlar, ağırlık `W`.
  - **Gpos:** en az bir pozitif yanıtı olan kenarlar, ağırlık `W+`.
  - **Gneg:** en az bir negatif yanıtı olan kenarlar, ağırlık `W-`.
- **Duygu etiketi:** Duygu analizi ekibinin `predicted_sentiment` (positive / negative / neutral) ve `sentiment_score` sütunları olduğu gibi kullanıldı.

---

## 3. Sonuçlar

### 3.1 Veri ve duygu dağılımı
- Toplam yorum 13.387, bunların 11.106'sı yanıt.
- Self-loop yanıt: 1.920 (865 benzersiz self-loop kenarı). Self-loop dışı yanıt: **9.186**, benzersiz kenar: **6.048**. Bu iki sayı veri ön işleme ekibinin `edges.csv` ve `weighted.csv` dosyalarıyla birebir tutuyor.
- Self-loop dışı yanıtlarda duygu dağılımı: **%55,2 negatif**, %22,4 pozitif, %22,4 nötr. Pozitif/negatif oranı 0,41, yani negatif yanıt sayısı pozitifin yaklaşık 2,5 katı.
- `sentiment_score` ortalaması −0,23 (aralık −0,985 ile +0,970).

### 3.2 Ağ topolojisi

| Metrik | Gdir | Gpos | Gneg |
|---|---|---|---|
| Düğüm | 5.586 | 2.071 | 3.639 |
| Kenar | 6.048 | 1.670 | 3.603 |
| Yoğunluk | 0,0002 | 0,0004 | 0,0003 |
| Karşılıklılık (reciprocity) | 0,034 | 0,017 | 0,039 |
| Zayıf bağlı bileşen sayısı | 501 | 449 | 474 |
| En büyük bileşen (düğüm) | 3.103 (%55,6) | 402 (%19,4) | 1.057 (%29,1) |
| Ortalama kümeleşme (yönsüz) | 0,016 | 0,0055 | 0,014 |
| Transitivite (yönsüz) | 0,012 | 0,006 | 0,014 |
| Derece assortativity | −0,205 | −0,201 | −0,175 |
| Louvain topluluk sayısı | 537 | 463 | 508 |
| Modülerlik (tüm ağ) | 0,933 | 0,980 | 0,943 |
| Modülerlik (en büyük bileşen) | 0,903 | 0,900 | 0,884 |
| Toplam ağırlık | 9.186 | 1.093,6 | 3.432,4 |

Gdir'de 5.586 düğüm var, veride 5.678 kullanıcı. Aradaki 92 kullanıcı yalnızca kendi yorumlarına yanıt yazdığı için self-loop çıkarılınca izole kalıp ağdan düştü.

**Yorum:**
- Ağ çok seyrek ve parçalı. Yoğunluk 0,0002, yüzlerce kopuk bileşen var.
- Karşılıklılık düşük (%3,4): etkileşimlerin büyük kısmı tek yönlü. Bu, "yönlü ağ" tercihini destekler.
- Kümeleşme ve transitivite çok düşük: ağ üçgenlerle değil, tek bir yorumun altına yığılan yanıtlarla (yıldız yapıları) şekilleniyor.
- Derece assortativity negatif: çok bağlantılı düğümler az bağlantılı düğümlere bağlanıyor, yıldız yapısıyla tutarlı.
- **Modülerlik değerleri (0,88 - 0,98) tek başına yorumlanmamalı.** Ağ yüzlerce kopuk parçadan oluştuğu için Louvain her parçayı ayrı topluluk sayar ve modülerlik yapay olarak yüksek çıkar. En büyük bileşendeki değer (0,88 - 0,90) daha dürüst bir ölçüdür, yine de yüksektir.

### 3.3 Merkeziyet ölçütleri

`centrality_results.csv` her ağ için şu sütunları içerir: `in_degree`, `out_degree`, `betweenness`, `closeness`, `pagerank`, `eigenvector_lwcc`, `hits_hub_lwcc`, `hits_authority_lwcc`, `in_strength`, `out_strength`, `in_largest_wcc`.

- Betweenness ve closeness'ta ağırlık mesafe olarak `1/ağırlık` alındı (güçlü bağ = yakın).
- Closeness yönlü ağda "diğerlerinin bu düğüme ulaşma yakınlığı" olarak okunmalıdır.
- Betweenness çoğu düğümde 0'dır, çünkü çoğu kullanıcı ya yalnızca yanıt yazıyor ya yalnızca yanıt alıyor. Köprü rolü yalnızca hem yazıp hem alan az sayıda kullanıcıda görülür.
- **Eigenvector ve HITS yalnızca en büyük zayıf bağlı bileşende hesaplandı** (diğer düğümlerde `NaN`, `in_largest_wcc = False`). Neden: tüm ağda hesaplandığında değerler sıfıra çöküyordu (1e-10 ile 1e-270 arası). Eigenvector yönsüz ağırlıklı izdüşümde hesaplandı.

**Önemli bulgu: iki farklı yoğunlaşma biçimi var**
1. **PageRank / in-degree tepesi (geniş tepki):** Gdir'de en çok yanıt alan iki kullanıcı 192 ve 167 yanıt alıyor. Gneg'de ilk sıradaki kullanıcının negatif yoğunluğu (`in_strength`) yaklaşık 97. Bu kullanıcılar hiç yanıt yazmıyor (out-degree 0), yani yalnızca ana yorum sahibi konumundalar.
2. **Eigenvector / HITS tepesi (yoğun çekirdek):** Bu çekirdekte `u_815e...` toplam 122 yanıt alıyor. Bunun **105'i yalnızca iki kullanıcıdan** (56 ve 49 yanıt, yaklaşık %86) geliyor. Bu iki kullanıcının yanıtlarının çoğu negatif (56'dan 37'si, 49'dan 32'si). Bu, birkaç kullanıcının tek bir hedefe tekrar tekrar yazdığı ısrarlı bir çatışma çekirdeğidir.

Yani iki ayrı kutuplaşma biçimi ayırt edilebiliyor: dağınık toplu tepki ve küçük gruplar arasında yoğun, ısrarlı negatif etkileşim.

**Henüz doğrulanmamış:** 1. maddedeki kullanıcıların "çok sayıda farklı kişiden birer ikişer yanıt aldığı" varsayımı. Bu, `in_concentration.csv` hücresiyle (her hedef için `unique_repliers` ve `top1_share`) ölçülebilir. Çalıştırıldıysa sonuç rapora eklenmeli, çalıştırılmadıysa "varsayım" diye yazılmalı.

---

## 4. Ön bildirimle uyumsuzluklar (rapor yazanlar bilmeli)

Ön bildirim ile uygulanan model arasında şu farklar var, raporda kısaca gerekçelendirilmeli:

1. **Düğüm tanımı:** Ön bildirimin metin kısmı düğüm özniteliği olarak Louvain etiketi, yöntem kısmı ise fandom etiketli düğümler diyor. Şematik çizim ve uygulama kullanıcı bazlıdır. Veri ön işleme aşaması bilerek kullanıcı fandomu tahmini yapmamıştır (yalnızca metindeki anahtar sözcükler `matched_keywords` olarak tutuluyor). Dolayısıyla bu bölümdeki ağ **kullanıcı-kullanıcı** ağıdır. Fandom bazlı topluluk ağı istenirse ayrıca kurulması gerekir.
2. **Assortativity:** Ön bildirim fandom etiketine göre eş seçimlilik öngörüyor, uygulanan ise **derece assortativity**'dir.
3. **Kenar ağırlığı:** Ön bildirimdeki "yanıt sayısı ve duygu yoğunluğu" tanımı `W`, `W+`, `W-` olarak somutlaştırıldı.
4. **Görevdeki "6 merkeziyet ölçütü":** Kesin liste belge yazılırken kesinleşmemişti. Tabloda in-degree, out-degree, betweenness, closeness, PageRank ve eigenvector bulunuyor, ek olarak HITS ve strength sütunları var. Görev tanımındaki liste farklıysa raporda yalnızca istenen altısı kullanılmalıdır.

---

## 5. Sınırlılıklar (raporda yazılmalı)

- Duygu etiketleri model çıktısıdır (BERTurk). Etiketlerin doğruluğu bu bölümde yeniden ölçülmedi.
- Hedef kullanıcı daima ana yorum sahibidir (YouTube'un düz yanıt yapısı).
- Yüksek in-strength "mağdur" ya da yüksek out-strength "agresör" anlamına gelmez. Çok tartışma çeken bir ana yorum sahibi de yüksek görünür. Bu yüzden raporda **"linç hedefi adayı"** ve **"yoğun negatif etkileşim çekirdeği"** gibi temkinli ifadeler kullanılmalı. Yorum içerikleri incelenmeden kesin hüküm verilmemeli.
- Ağ parçalı olduğu için modülerlik ve spektral ölçütler dikkatle yorumlanmalı (bkz. 3.2 ve 3.3).
- Veri yalnızca seçilen K-pop içeriklerinin Türkçe yorumlarını kapsar, genelleme yapılamaz.

---

## 6. Rapor ve sunum için hazır cümleler

- "Ağ, 5.586 düğüm ve 6.048 yönlü kenardan oluşmaktadır. Yoğunluk 0,0002, karşılıklılık %3,4'tür; etkileşimlerin büyük kısmı tek yönlüdür."
- "Self-loop yanıtlar (1.920 yanıt) kullanıcılar arası etkileşim sayılmamış, ağ dışında bırakılmış ve ayrıca raporlanmıştır."
- "Kullanıcılar arası yanıtların %55,2'si negatif, %22,4'ü pozitif, %22,4'ü nötrdür. Negatif yanıt sayısı pozitifin yaklaşık 2,5 katıdır."
- "Ağ yüzlerce kopuk bileşenden oluştuğu için genel modülerlik değeri yapay olarak yüksektir; en büyük bileşende modülerlik 0,90'dır."
- "Spektral ölçütler (eigenvector, HITS) yalnızca en büyük zayıf bağlı bileşende hesaplanmış, ağırlıklı etkileşimin yoğun olduğu küçük bir çekirdekte yoğunlaşmıştır. Bu nedenle sıralamaları PageRank'ten farklıdır."
- "Bir kullanıcının aldığı 122 yanıtın yaklaşık %86'sı yalnızca iki kullanıcıdan gelmiş ve büyük kısmı negatiftir. Bu, dağınık toplu tepkiden farklı, yoğun ve ısrarlı bir çatışma çekirdeğine işaret eder."

**Sunum için önerilen sıra (ağ bölümü, 3-4 slayt):**
1. Ağın kurulumu: düğüm, yönlü kenar, W / W+ / W-, üç ağ (şematik çizimle).
2. Duygu dağılımı ve temel topoloji tablosu (3.1 ve 3.2).
3. Merkeziyet: iki yoğunlaşma biçimi (3.3).
4. Gephi görseli (Gdir: topluluğa göre renk, Gneg: kenar kalınlığı `W-`) ve sınırlılıklar.

---

## 7. Sıradakiler için yapılacaklar

- **Rapor yazacaklar:** Bölüm 3 (sonuçlar), 4 (ön bildirimden farklar) ve 5 (sınırlılıklar) doğrudan kullanılabilir.
- **Sunum hazırlayacaklar:** Bölüm 6'daki slayt sırası ve rakamlar yeterli. Görsel için `outputs/graphs/*.gexf` dosyalarını Gephi'de açın.
- **Fandom bazlı analiz yapacaklar:** Bu bölümün çıktıları kullanıcı bazlıdır, fandom etiketi içermez.
- **Duygu analizi ekibi:** Etiket doğruluğundan örneklem kontrol sonucu varsa rapora eklenebilir.
