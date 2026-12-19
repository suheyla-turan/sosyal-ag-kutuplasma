# K-pop Topluluklarında Dijital Kutuplaşma ve İşaretli Ağ Analizi: 15 Başlıkta Veri ve Görseller

Bu raporda her başlık için temel sayılar, görsel ve kısa bir yorum bulunur. **Yeni** işaretli analizler `src/tie_link_analysis.py` ile hesaplandı. Diğer sonuçlar projenin mevcut tablolarından alındı.

**Ağlar**
- **Gdir:** kullanıcılar arası bütün yanıtlar
- **Gpos:** en az bir pozitif yanıt içeren bağlar
- **Gneg:** en az bir negatif yanıt içeren bağlar

Yol, kümelenme, köprü ve benzerlik hesaplarında bağların yönü dikkate alınmadı. `u_3a1d` gibi adlar anonim kimliklerin kısaltmasıdır.

---

## 1. Araştırma Soruları ve Veri Seti

**Amaç:** K-pop içerikli Türkçe YouTube yorumlarında kimin kime, hangi duyguyla yanıt verdiğini incelemek ve kutuplaşmayı ağ üzerinden ölçmek.

**Araştırma soruları**
1. Etkileşim ağı nasıl bir yapıda ve etkileşim kimlerde yoğunlaşıyor?
2. Hangi topluluklar var ve onları ne bir arada tutuyor?
3. Kullanıcılar kendi grubunu konuşanlarla mı, başkalarıyla mı etkileşime giriyor?
4. Hangi ilişkiler ittifak, hangileri çatışma?

| Ölçü | Değer |
|---|---|
| Yorum | 13.387 (2.281 ana yorum, 11.106 yanıt) |
| Video | 56 |
| Yorum yazan kullanıcı | 5.677 |
| Yalnızca bir yorum yazan kullanıcı | %59,6 |
| En büyük videonun yorum payı | %33,9 |

![Veri özeti](../figures/baglanti_veri_ozeti.png)

**Ön işleme ve anonimleştirme:** Yorumlarda K-pop anahtar kelimeleri eşleştirilmiş, kullanıcı kimlikleri `u_…` biçiminde takma adlara çevrilmiştir.

> **Eksik:** YouTube API ile veri toplama ve ön işleme kodu depoda yok. Bu adımların nasıl yapıldığı buradan doğrulanamıyor.

---

## 2. Duygu Analizi ve Ağ Modeli

| Küme | Negatif | Nötr | Pozitif | n |
|---|---|---|---|---|
| Ana yorumlar | %43,8 | %27,0 | %29,2 | 2.281 |
| Tüm yanıtlar | %55,1 | %22,6 | %22,4 | 11.106 |
| Kullanıcılar arası yanıtlar | %55,2 | %22,4 | %22,4 | 9.186 |

![Duygu dağılımı](../figures/baglanti_duygu_dagilimi.png)

**Ağ modeli**
- **Düğüm:** kullanıcı
- **Kenar:** yanıtı yazandan yanıt alana giden yönlü bağ
- **Ağırlık:** yanıt sayısı (W) veya duygu skorlarının mutlak toplamı
- **İşaret:** pozitif yanıtlar Gpos'a, negatif yanıtlar Gneg'e girer. Aynı bağ iki ağda da bulunabilir.

| | Gdir | Gpos | Gneg |
|---|---|---|---|
| Düğüm | 5.586 | 2.071 | 3.639 |
| Kenar | 6.048 | 1.670 | 3.603 |

| Pozitif ağ | Negatif ağ |
|---|---|
| ![Gpos](../figures/Gpos_ag_topluluk.png) | ![Gneg](../figures/Gneg_ag_topluluk.png) |

**Yorum:** Yanıtlar ana yorumlardan daha negatiftir. BERTürk etiketlerinin doğruluğu bu veri üzerinde ölçülmediği için bütün duygu oranları temkinle okunmalıdır.

---

## 3. Güçlü ve Zayıf Bağlar (yeni)

Bağ gücü, iki kullanıcı arasındaki toplam yanıt sayısıdır. Eşikler bu çalışma için seçildi.

| Bağ | Bağ sayısı | Bağların payı | Yanıtların payı | Negatif (%95 aralık) | Pozitif | Ortak komşusu olan |
|---|---|---|---|---|---|---|
| Zayıf (1 yanıt) | 4.566 | %76,8 | %49,7 | %52,3 (50,8-53,8) | %22,4 | %5,8 |
| Orta (2 yanıt) | 762 | %12,8 | %16,6 | %58,1 (55,3-61,0) | %21,5 | %10,8 |
| Güçlü (3+ yanıt) | 616 | %10,4 | %33,7 | %58,1 (55,7-60,4) | %22,9 | %15,6 |

![Bağ gücü](../figures/baglanti_bag_gucu.png)

**Yorum**
- **Güçlü bağ dostluk anlamına gelmiyor.** Tekrarlanan etkileşimde negatif pay yaklaşık 6 puan daha yüksek, pozitif pay ise aynı.
- Bağların %10'u yanıtların üçte birini taşıyor.
- İki veya daha fazla yanıt içeren 1.378 bağın 457'sinde (%33) hem pozitif hem negatif yanıt var.

---

## 4. Düğüm Dereceleri ve Derece Dağılımı

| Gdir | Ortalama | En yüksek | Sıfır olan pay | İlk %1'in payı |
|---|---|---|---|---|
| İç derece (kaç kişiden yanıt aldı) | 1,08 | 103 | %61,6 | %27,7 |
| Dış derece (kaç kişiye yanıt yazdı) | 1,08 | 33 | %31,2 | %13,5 |
| Toplam derece | 2,17 | 103 | %0 | %15,8 |
| İç güç (duygu ağırlıklı) | 0,86 | 113,0 | %61,6 | %33,7 |
| Dış güç (duygu ağırlıklı) | 0,86 | 54,9 | %31,2 | %18,6 |

![Derece dağılımı](../figures/topoloji_derece_dagilimi.png)

**Yorum:** Yanıt almak, yanıt yazmaktan çok daha eşitsiz dağılıyor. Kullanıcıların %62'si hiç yanıt almamışken bir kullanıcı 103 farklı kişiden yanıt almış.

---

## 5. Ağın Yapısal Özellikleri

| Ölçü | Gdir | Gpos | Gneg |
|---|---|---|---|
| Yoğunluk | 0,00019 | 0,00039 | 0,00027 |
| Bağlı bileşen | 501 | 449 | 474 |
| En büyük bileşen | 3.103 (%55,6) | 402 (%19,4) | 1.057 (%29,0) |
| Ortalama en kısa yol* | 9,35 | 9,60 | 7,08 |
| Çap* | 28 | 23 | 21 |
| Karşılıklılık | %3,4 | %1,7 | %3,9 |

\* En büyük bileşende, yön dikkate alınmadan.

![Yol uzunluğu ve bileşenler](../figures/baglanti_yol_bilesen.png)

![Gdir, tüm ağ](../figures/Gdir_tum_ag.png)

**Yorum:** Ağ seyrek ve parçalıdır. Etkileşimlerin %96'dan fazlası tek yönlüdür. YouTube yanıtları çoğunlukla ana yorum sahibine bağladığı için gerçek karşılıklılık daha yüksek olabilir.

---

## 6. Merkezilik Ölçümleri

Gdir'in en büyük bileşeninde ilk beş kullanıcı:

| Sıra | İç derece | Arasındalık | Yakınlık | Özvektör |
|---|---|---|---|---|
| 1 | u_3a1d | u_9145 | u_3a1d | u_815e |
| 2 | u_fe8f | u_3134 | u_fe8f | u_c13c |
| 3 | u_e691 | u_dad7 | u_e691 | u_3210 |
| 4 | u_62c3 | u_1ef7 | u_79bf | u_e5bf |
| 5 | u_79bf | u_900f | u_62c3 | u_0667 |

![İlk 8 kullanıcı](../figures/baglanti_merkezilik_ilk8.png)

![Ölçütler arası korelasyon](../figures/baglanti_merkezilik_korelasyon.png)

**Yorum: "önemli kullanıcı" üç ayrı anlama geliyor**
- **Çok tepki çekenler:** İç derece, yakınlık ve PageRank neredeyse aynı sıralamayı veriyor (Spearman 0,99).
- **Aracı konumda olanlar:** Arasındalık farklı kullanıcıları öne çıkarıyor.
- **Yoğun çekirdek:** Özvektör, kendi aralarında çok sayıda yanıt bulunan küçük bir grubu öne çıkarıyor.

---

## 7. PageRank, Ortak Komşular ve Benzerlik (yeni)

**PageRank ilk beş:** u_fe8f, u_3a1d, u_e691, u_79bf, u_62c3. Birinci kullanıcı toplam PageRank'in %1,6'sını alıyor.

| Ölçü | Değer |
|---|---|
| Olası kullanıcı çifti | 15.598.905 |
| En az 1 ortak komşusu olan çift | 51.862 (%0,33) |
| En az 2 ortak komşusu olan çift | 1.212 |
| İki ucu da 3+ komşulu, ortak komşusu olan çift | 5.026 |
| Bu çiftlerde medyan Jaccard | 0,10 |
| Bu çiftlerde medyan kosinüs | 0,14 |
| Jaccard ile kosinüsün Spearman korelasyonu | 0,62 |

![Benzerlik](../figures/baglanti_benzerlik.png)

![Kosinüs matrisi](../figures/baglanti_benzerlik_matris.png)

**Yorum**
- Ortak komşulu çiftlerin %98'inin yalnızca bir ortak komşusu var. Çoğu, aynı yoruma yanıt yazmış iki kişi.
- Bu çiftlerin %38'inde Jaccard 1 çıkıyor, çünkü iki kullanıcının da tek komşusu aynı kişi. Bu nedenle karşılaştırma 3+ komşulu kullanıcılarla yapıldı.
- Ortak komşusu olan çiftlerin %65-77'si aynı grubu konuşuyor, rastgele çiftlerde bu oran %24. Fark kısmen aynı videoda bulunmaktan kaynaklanabilir.
- Jaccard yükseldikçe aynı grubu konuşma oranı düzenli biçimde artmıyor.

---

## 8. İleri Bağlantı Analizi: HITS ve SimRank (SimRank yeni)

| Ölçü | Değer |
|---|---|
| En yüksek authority | u_815e (toplam authority'nin %54,2'si) |
| En yüksek hub'lar | u_c13c (%44,9) ve u_3210 (%38,0) |
| PageRank ile authority ilk 20'sinde ortak kullanıcı | 1 |
| PageRank ile hub ilk 20'sinde ortak kullanıcı | 0 |
| PageRank ile authority Spearman korelasyonu | 0,57 |
| SimRank ile Jaccard Spearman korelasyonu (3+ komşulu çiftler) | 0,78 |
| SimRank > 0,001 olan çift | %17,7 (ortak komşusu olan çift: %0,9) |

![HITS ve SimRank](../figures/baglanti_hits_simrank.png)

**Yorum**
- **PageRank ve HITS farklı şeyleri gösteriyor.** PageRank çok sayıda kişiden yanıt alanları, HITS ise birkaç kullanıcının yoğun biçimde yazdığı tek bir çekirdeği buluyor.
- HITS puanlarının bu kadar az kişide toplanması, yöntemin bu ağda genel bir "etkili kullanıcı" listesi için uygun olmadığını gösteriyor.
- **SimRank'in katkısı:** Ortak komşusu olmayan çiftlere de benzerlik verebiliyor. Ortak komşulu çiftlerde ise büyük ölçüde Jaccard ile aynı yönde sonuç veriyor.

---

## 9. Homofili ve Konu Etiketleri

**En sık konuşulan gruplar (kullanıcı sayısı):** BTS 887, BLACKPINK 792, Stray Kids 308, TWICE 179, KATSEYE 165, NewJeans 136.

| Ağ | Aynı grubu konuşanlar arasındaki bağ | Fandom r | Video etkisiyle beklenen r | Derece r |
|---|---|---|---|---|
| Gdir | %76,0 | 0,69 | 0,50 | −0,21 |
| Gpos | %74,4 | 0,66 | 0,49 | −0,20 |
| Gneg | %78,2 | 0,71 | 0,54 | −0,18 |

![Karışım matrisi](../figures/fandom_karisim_matrisi.png)

**TF-IDF ile etiketlenen topluluk örnekleri**

| Topluluk | Etiket | Ayırt edici terimler |
|---|---|---|
| 9 | NewJeans / HYBE | nj, newjeans, heejin, hybe |
| 18 | KATSEYE | siyahi, manon, lara, ırkçılık |
| 0 | BTS / EXO | jk, detone, nesil, chen |

![Topluluk ve fandom ısı haritası](../figures/topluluk_fandom_isi_haritasi.png)

**Yorum:** Kullanıcılar aynı grubu konuşanlarla etkileşiyor. Bunun önemli bir kısmı aynı videoda bulunmaktan geliyor, ama video etkisi çıkarıldığında da fark kalıyor. Homofili negatif ağda da güçlü: tartışmalar çoğunlukla aynı grup etrafında dönüyor. Etiket, kullanıcının en çok andığı gruptur ve hayranlık anlamına gelmez.

---

## 10. Zayıf Bağların Gücü ve Köprüler (yeni)

Granovetter (1973) iki şey öngörür: farklı çevreleri birbirine bağlayan köprüler çoğunlukla zayıf bağlardır ve güçlü bağlı kişilerin ortak tanıdığı daha fazladır.

| Bağ türü | Sayı | Zayıf bağ oranı (%95 aralık) |
|---|---|---|
| Uç köprü (tek kişiyi ağa bağlar) | 3.516 | %81,1 (79,8-82,4) |
| İç köprü (iki grup kullanıcıyı bağlar) | 461 | %80,9 (77,1-84,2) |
| Köprü olmayan | 1.967 | %68,2 (66,1-70,2) |

| Granovetter testi | Birinci grup | İkinci grup | Fisher p | Teoriyle uyum |
|---|---|---|---|---|
| Zayıf bağ oranı: iç köprü / köprü olmayan | %80,9 | %68,2 | < 0,001 | Uyumlu |
| Zayıf bağ oranı: topluluklar arası / topluluk içi | %70,0 | %58,8 | 0,007 | Uyumlu |
| Ortak komşusu olan bağ: zayıf / güçlü | %5,8 | %15,6 | < 0,001 | Uyumlu |
| Zayıf bağ oranı: farklı grup / aynı grup | %71,9 | %71,0 | 0,73 | Fark yok |

![Köprüler ve bağ çıkarma deneyi](../figures/baglanti_kopru.png)

![Köprü ağı](../figures/baglanti_kopru_agi.png)

**Yorum**
- **Teori yapısal olarak destekleniyor.** Köprüler daha sık zayıf bağ ve güçlü bağlarda ortak komşu daha yaygın.
- **Fandomlar arasında destek yok.** Farklı grupları konuşanlar arasındaki bağlar daha zayıf değil.
- **Zayıf bağların ağı ayakta tutma etkisi sınırlı.** Bağların %25'i çıkarıldığında en büyük parçada kalan kullanıcı, zayıflardan başlanınca %66, güçlülerden başlanınca %77, rastgele seçimde %68. Yaklaşık %40'tan sonra sıralama tersine dönüyor.
- Bağların %67'si köprü olduğu için "köprü" burada ayrıcalıklı bir konum değil. 10 veya daha fazla kişiyi ayıran köprü sayısı yalnızca 48.

**Köprü kullanıcılar**

Bağları iki veya daha fazla topluluğa dağılan 133 kullanıcı var. Bunların 70'i bir topluluğun üyesi, 63'ü hiçbir büyük topluluğa ait değil. Üye olanlar kendi topluluklarına %30, bağlandıkları diğer topluluğa %80 oranında negatif yazıyor.

![Köprü kullanıcı profili](../figures/ortusme_kopru_profili.png)

Bu nedenle köprüler burada uzlaşma kanalından çok, tartışmanın topluluklar arasında taşındığı noktalar gibi görünüyor. Bilginin gerçekten yayılıp yayılmadığı ölçülmedi.

---

## 11. Üçlü Kapanma ve Kümelenme (yeni)

Üçlü kapanma, ortak bir bağlantısı olan iki kişinin zamanla birbirine de bağlanmasıdır.

| Ölçü (Gdir, tüm ağ) | Değer |
|---|---|
| İki bağlı yol (üçlü) | 53.395 |
| Üçgen | 213 |
| Global kümelenme | 0,012 |
| Ortalama yerel kümelenme | 0,016 (2+ komşulu kullanıcılarda 0,052) |
| Yerel kümelenmesi sıfır olan kullanıcı | %95,1 |
| Üçgende yer alan kullanıcı | 271 |
| İki ucu da ağda bulunan yeni bağlardan üçgen kapatanlar | 173 / 1.333 (%13,0) |

![Üçlü kapanma](../figures/baglanti_uclu_kapanma.png)

**İşaretli üçgenler:** 213 üçgenin 119'unda üç bağ da net negatif. Yapısal denge kuramına göre dengeli olan üçgen sayısı 78. İşaretler rastgele dağıtılsaydı beklenen sayı 87 (74-99) olurdu. Yani ağda denge yönünde bir eğilim görülmüyor.

**Yorum:** Üçlü kapanma çok zayıf. Kullanıcılar ortak tanıdıklar üzerinden değil, aynı yoruma yanıt yazarak bağlanıyor.

---

## 12. Topluluk Tespiti: Louvain ve Leiden (karşılaştırma yeni)

Amaç, kendi aralarında yoğun pozitif etkileşim bulunan kullanıcı gruplarını bulmaktır. İki yöntem de Gpos üzerinde, aynı ağırlıklarla ve 20 farklı başlangıç tohumuyla çalıştırıldı.

| Kapsam | Yöntem | Topluluk (ort.) | Modülerlik Q (ort.) | Tohumlar arası ARI |
|---|---|---|---|---|
| Tüm Gpos | Louvain | 463,1 | 0,9800 | 0,981 |
| Tüm Gpos | Leiden | 463,6 | 0,9801 | 0,993 |
| En büyük bileşen | Louvain | 23,2 | 0,9000 | 0,983 |
| En büyük bileşen | Leiden | 24,0 | 0,8997 | 0,994 |

**İki yöntemin benzerliği:** tüm Gpos'ta ARI 0,98, en büyük bileşende 0,97.

![Louvain ve Leiden](../figures/baglanti_louvain_leiden.png)

![Çözünürlük testi](../figures/louvain_resolution_duyarlilik.png)

**Yorum**
- **Topluluklar yöntem seçimine bağlı değil.** Leiden biraz daha kararlı, modülerlikler neredeyse aynı. Louvain'in bilinen kusuru olan kopuk topluluklar bu ağda hiç oluşmadı.
- **Yüksek Q tek başına kanıt değil.** Ağırlıksız hesapta gerçek ağın Q değeri 0,887, derece dağılımı korunmuş rastgele ağınki 0,874. Yüksek değer büyük ölçüde ağın seyrekliğinden geliyor.

---

## 13. Ayrık ve Kesişen Topluluklar

| Yöntem | Sonuç |
|---|---|
| Ayrık (Louvain) | 463 topluluk, 41'inde 10+ üye. Her kullanıcı tek topluluğa ait. |
| Kesişen (CPM, k = 3) | Gdir'de 61 topluluk, kullanıcıların %4,9'u ve 23 örtüşen kullanıcı. Gpos'ta %1,4 ve örtüşen yok. |
| Louvain'den türetilen örtüşme | 133 örtüşen kullanıcı. Eşiğe göre (%20-40) 168 ile 54 arasında değişiyor. |

![CPM kapsaması](../figures/ortusme_cpm_kapsama.png)

![Örtüşen topluluk ağı](../figures/ortusme_topluluk_ag.png)

**Birden fazla fandoma ilgi:** Örtüşen kullanıcıların %41'i, tek topluluklu kullanıcıların %49'u iki veya daha fazla grubu anıyor (p = 0,22). Birden çok grupla ilgilenenlerin köprü kurduğu görüşü desteklenmiyor.

**Louvain'in sınırlılığı:** Her kullanıcıyı tek topluluğa koyduğu için bu 133 kişinin ikili konumunu gösteremiyor. En çok örtüşen çift, birbiriyle çatışan iki NewJeans/HYBE topluluğu (9 ve 17, 19 ortak kullanıcı).

---

## 14. Güç Kanunu ve Karmaşık Sistemler

| Toplam derece | α | Uyum testi p | Log-normal ile karşılaştırma |
|---|---|---|---|
| Gdir | 2,28 | 0,74 | Log-normal daha iyi (p = 0,003) |
| Gpos | 2,64 | 0,98 | Ayırt edilemiyor (p = 0,40) |
| Gneg | 2,34 | 0,27 | Log-normal daha iyi (p = 0,018) |

![Güç kanunu](../figures/topoloji_guc_kanunu.png)

| Gdir, en büyük bileşen | Gerçek ağ | Erdős-Rényi | Derece korunan rastgele |
|---|---|---|---|
| Ortalama yol | 9,35 | 11,87 | 5,56 |
| Çap | 28 | 27,0 | 15,7 |
| Ortalama kümelenme | 0,0102 | 0,0002 | 0,0028 |
| Modülerlik (ağırlıksız) | 0,884 | 0,824 | 0,820 |

![Gerçek ve rastgele ağlar](../figures/topoloji_gercek_vs_rastgele.png)

![Küçük dünya](../figures/topoloji_kucuk_dunya.png)

| Özellik | Bu ağda |
|---|---|
| Ağır kuyruk ve merkez kullanıcılar | Var |
| Seyreklik | Var |
| Ölçekten bağımsızlık | Desteklenmiyor |
| Küçük dünya | Yok: kümelenme çok düşük |
| Tek parça dev bileşen | Yok: en büyük bileşen %56 |

**Yorum:** Ağ, gerçek dünya ağlarının bazı özelliklerini taşıyor, ama "ölçekten bağımsız" veya "küçük dünya" olarak adlandırılmamalı.

---

## 15. Dijital Kutuplaşma Analizi ve Sonuçlar

| İlişki | Negatif | Nötr | Pozitif | n |
|---|---|---|---|---|
| Aynı grubu konuşanlar | %54,7 | %21,5 | %23,8 | 2.575 |
| Farklı grupları konuşanlar | %49,3 | %25,3 | %25,3 | 817 |
| Aynı Louvain topluluğu | %38,2 | %13,2 | %48,6 | 2.446 |
| Farklı Louvain toplulukları | %70,6 | %21,6 | %7,8 | 245 |

![Grup içi ve arası](../figures/baglanti_ici_arasi.png)

Louvain satırları yöntem gereği yanlıdır: topluluklar pozitif bağlardan kurulduğu için içleri pozitif, araları negatif çıkar. Fandom satırlarında bu sorun yok.

**Çatışma ve ittifak sinyalleri** (Wilson alt sınırı genel oranı aşan gruplar arası yönler)

| Yön | n | Negatif | Pozitif | Sinyal |
|---|---|---|---|---|
| NewJeans → BTS | 44 | %84 | %7 | Çatışma |
| BTS → NewJeans | 68 | %78 | %13 | Çatışma |
| BLACKPINK → TWICE | 41 | %17 | %44 | İttifak |
| BTS → Stray Kids | 70 | %49 | %34 | İttifak |
| BLACKPINK → BTS | 168 | %42 | %30 | İttifak |

"İttifak", pozitif payın genel orandan (%22,4) yüksek olduğunu gösterir. Son iki yönde negatif yanıtlar hâlâ pozitiflerden fazladır.

![İttifak ve çatışma ağı](../figures/fandom_ittifak_catisma_ag.png)

![İttifak ve çatışma ısı haritası](../figures/fandom_ittifak_catisma_isi_haritasi.png)

### Araştırma sorularının yanıtları

1. **Yapı:** Ağ seyrek, parçalı ve yıldız biçimli. Yanıtlar az sayıda ana yorum sahibinde toplanıyor.
2. **Topluluklar:** Çoğunlukla belirli videolardaki tartışmaların etrafında kuruluyorlar. Louvain ve Leiden aynı yapıyı buluyor.
3. **Etkileşim eğilimi:** Kullanıcılar çoğunlukla aynı grubu konuşanlarla etkileşiyor. Bu etkileşim en az gruplar arası kadar negatif.
4. **Çatışma ve ittifak:** En net çatışma, iki yönde de NewJeans ile BTS arasında. En net olumlu ilişki BLACKPINK'ten TWICE'a doğru.

**Genel sonuç:** Kutuplaşma, birbirine düşman iki fandom kampından çok, aynı konu etrafında taraf tutma ve dağınık negatif tepki biçiminde görünüyor.

### Sınırlılıklar

- Duygu etiketlerinin doğruluğu ölçülmedi. Bütün pozitif ve negatif oranlar bu etiketlere dayanıyor.
- YouTube yanıtları çoğunlukla ana yorum sahibine bağlı görünüyor. Bu durum karşılıklılığı ve üçgen sayısını düşürüyor olabilir.
- Tek bir video yorumların üçte birini oluşturuyor. Sonuçlar bütün K-pop topluluklarına genellenemez.
- Yeni Fisher testleri ve benzerlik aralıkları bağları bağımsız sayıyor. Aynı kişinin birçok bağı olduğu için gerçek belirsizlik daha geniş.
- Zayıf ve güçlü bağ eşikleri ile örtüşme eşiği araştırmacı tercihi.

### Gelecek çalışmalar

- Elle etiketlenmiş bir yorum örneğiyle duygu modelinin doğruluğunu ölçmek
- Yorum metnindeki `@kullanıcı` ifadelerinden yanıtın gerçek hedefini bulmak
- Veri toplama ve ön işleme kodunu depoya eklemek

---

## Yeniden üretme

```
python main.py
python src/tie_link_analysis.py
```

Yeni tablolar `outputs/tables/link_*.csv`, yeni görseller `outputs/figures/baglanti_*.png` adıyla kaydedilir.
