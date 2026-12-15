# Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi

**BLM4150 Sosyal Ağ Analizi: Dönem Projesi Final Raporu**

Veri: K-pop içerikli 56 YouTube videosunun Türkçe yorumları (13.387 yorum, 11.106 yanıt)
Kod ve çıktılar: bu depo. Bütün tablolar `python main.py` ile yeniden üretilir.

---

## Özet

Bu çalışmada K-pop içerikli Türkçe YouTube yorumlarındaki kutuplaşma, kullanıcılar arası yanıt ağı üzerinden incelenmiştir.

**Ağ ve yöntem:**
- **Düğüm:** kullanıcı.
- **Kenar:** yanıt yazandan yanıt verilen yorumun sahibine giden yönlü bağ.
- **Ağırlık:** yanıt sayısı ile BERTurk duygu modelinin ürettiği pozitif ve negatif yoğunluk.
- **Kurulan ağlar:** genel (Gdir), pozitif (Gpos) ve negatif (Gneg) etkileşim ağları.
- **Uygulanan analizler:** merkeziyet ölçütleri, Louvain topluluk tespiti, TF-IDF ile topluluk etiketleme, fandom assortativity, işaretli topluluk tespiti, topluluklar arası yönlü ittifak/çatışma analizi. İttifak/çatışma analizinde küçük örneklem kontrolü için Wilson güven aralığı kullanılmıştır.

**Bulgular:**
1. **Kullanıcılar arası etkileşim baskın biçimde negatiftir.** Yanıtların %55,2'si negatif, %22,4'ü pozitiftir.
2. **Ağ çok seyrek ve parçalıdır.** Yoğunluk 0,0002'dir ve ağda 501 kopuk bileşen vardır. Etkileşim, tek bir yorumun altına yığılan yanıtlarla oluşan yıldız yapılarında yoğunlaşmaktadır. Karşılıklılık %3,4'tür.
3. **Topluluklar kalıcı fandomlardan çok tartışma merkezlidir.** Toplulukların yarısı yalnızca 1-2 videonun yorumlarından oluşmaktadır.
4. **Kutuplaşma ağırlıklı olarak aynı grup etrafında taraf tutma biçimindedir.** Fandom assortativity negatif ağda da yüksektir (r = 0,71). Negatif yanıtlar çoğunlukla aynı grubu konuşan kullanıcılar arasında gerçekleşmektedir.
5. **Gruplar arası en belirgin çatışma ekseni NewJeans ↔ BTS'tir.** Bu eksen iki yönde de çatışmadır: yanıtların %84'ü ve %78'i negatiftir. Eksen, HYBE-ADOR anlaşmazlığıyla örtüşmektedir. Louvain düzeyinde aynı anlaşmazlığın iki karşıt tarafı iki ayrı topluluk olarak ortaya çıkmaktadır.
6. **Wilson kontrolü belirleyicidir.** Louvain toplulukları arasındaki 84 yönlü çiftten 36'sı ham oranla %100 negatif görünmektedir. Wilson alt sınırı kullanıldığında yalnızca 4 çift çatışma olarak kalmaktadır.

---

## 1. Giriş ve araştırma soruları

Fandom toplulukları çevrimiçi kutuplaşmanın yoğun yaşandığı alanlardan biridir. Bu proje şu sorulara yanıt arar:

1. Kullanıcılar arası etkileşim ağının yapısı nasıldır? Etkileşim kimlerde yoğunlaşmaktadır?
2. Ağda hangi topluluklar vardır ve bu toplulukları ne bir arada tutar?
3. Kullanıcılar kendi grubunu konuşanlarla mı, başka grupların kitlesiyle mi etkileşime girmektedir?
4. Topluluklar ve fandom grupları arasında hangi ilişkiler ittifak, hangileri çatışma niteliğindedir? Bu ilişkiler simetrik midir?

---

## 2. Veri

| Özellik | Değer |
|---|---|
| Video sayısı | 56 |
| Yorum sayısı | 13.387 |
| Yanıt sayısı | 11.106 |
| Kullanıcı sayısı | 5.678 (anonim `u_...` kimlikleri) |
| Yorum kategorileri | genel izleyici 7.266 · K-pop ifadeli yanıt 3.840 · K-pop ana yorum 2.281 |
| Duygu etiketi (tüm yorumlar) | negatif %53,1 · pozitif %23,5 · nötr %23,3 |
| Model güveni (`confidence_score`) | ortalama 0,73, medyan 0,75 |

**Duygu etiketleri:** BERTurk tabanlı modelin çıktısıdır. Her yorumun bir etiketi (`predicted_sentiment`: positive / negative / neutral) ve −1 ile +1 arasında bir skoru (`sentiment_score`) vardır.

**Gizlilik:**
- Kullanıcı kimlikleri anonimleştirilmiştir. Anonim kimlikleri gerçek hesaplarla eşleştiren tablo (`user_mapping.csv`) ve ham veri (`data/`) depoya konmamıştır.
- Raporda tek tek kullanıcılar adlarıyla değil, yalnızca rolleriyle anılmaktadır.

---

## 3. Yöntem

### 3.1 Ağ inşası (`src/network_construction.py`)

- **Düğüm:** benzersiz kullanıcı.
- **Yönlü kenar:** yanıtı yazan → yanıt verilen ana yorumun sahibi. YouTube'da yanıtlar her zaman ana yoruma bağlandığı için hedef daima ana yorum sahibidir.
- **Self-loop:** Kişinin kendi yorumuna yazdığı 1.920 yanıt kullanıcılar arası etkileşim sayılmamış ve ağdan çıkarılmıştır. Kalan 9.186 yanıt, 6.048 benzersiz yönlü kenar oluşturur.
- **Ağırlıklar:**
  - `W`: kullanıcı çifti arasındaki yanıt sayısı. Nötr yanıtlar yalnızca bu ağırlığa girer.
  - `W+`: pozitif yanıtların |duygu skoru| toplamı.
  - `W−`: negatif yanıtların |duygu skoru| toplamı.
- **Üç ağ:**
  - **Gdir:** bütün yanıtlar, ağırlık `W`.
  - **Gpos:** en az bir pozitif yanıtı olan kenarlar, ağırlık `W+`.
  - **Gneg:** en az bir negatif yanıtı olan kenarlar, ağırlık `W−`.

  Ayrı ağlar kurulmasının nedeni, destek ilişkilerini çatışma ilişkilerinden ayırarak analiz edebilmektir.

### 3.2 Merkeziyet (`src/centrality_analysis.py`)

- **Hesaplanan ölçütler:** in/out-degree, betweenness, closeness, PageRank, eigenvector, HITS (hub/authority) ve ağırlıklı derece (strength).
- **Betweenness ve closeness:** mesafe `1/ağırlık` olarak alınmıştır. Böylece güçlü bağ "yakın" sayılır.
- **Eigenvector ve HITS:** Yalnızca en büyük zayıf bağlı bileşende hesaplanmıştır. Ağ yüzlerce kopuk parçadan oluştuğu için tüm ağda bu değerler sayısal olarak sıfıra çökmektedir.

### 3.3 Topluluk tespiti ve etiketleme (`src/community_analysis.py`, `src/fandom_labels.py`)

- **Hangi ağda:** Louvain, pozitif ağda (Gpos) çalıştırılmıştır. Gerekçe: pozitif yanıt, aynı tarafta duran kullanıcıları birbirine bağlar.
- **γ seçimi:** Resolution parametresi γ = 0,25 ile 3 arasında, her değer için 5 farklı seed ile test edilmiştir. γ = 1 seçilmiştir. Gerekçeler:
  - Standart modülerlik bu değerde en yüksektir (Q = 0,980).
  - Bölümleme seed'den bağımsızdır (NMI ≈ 0,99).
- **Etiketleme:** 10 ve üzeri üyesi olan 41 topluluk etiketlenmiştir.
  - Her topluluğun yorumlarından tek bir doküman oluşturulmuş ve sublinear TF-IDF (1-2 gram) uygulanmıştır.
  - Ayırt edici terimler, fandom anahtar kelimeleri ve örnek yorumlar birlikte incelenerek topluluklara elle keşifsel bir fandom etiketi verilmiştir.

### 3.4 Fandom assortativity ve işaretli topluluk tespiti

- **Fandom assortativity:**
  - Her kullanıcıya kendi yorumlarında en çok andığı K-pop grubu etiket olarak verilmiştir. 2.626 kullanıcı etiketlenebilmiştir.
  - Newman r katsayısı Gdir, Gpos ve Gneg için ayrı hesaplanmıştır.
  - Sonuçlar iki permütasyon testiyle karşılaştırılmıştır: etiketleri tüm ağda serbestçe ve yalnızca aynı video içinde karıştırma (1000'er tekrar).
  - Louvain etiketleri bu ölçümde kullanılmamıştır. Topluluklar ağın kendi bağlarından çıktığı için sonuç döngüsel olurdu.
- **İşaretli topluluk tespiti (ek analiz):**
  - Pozitif ve negatif bağlar birlikte kullanılmıştır: işaretli modülerlik (Traag ve Bruggeman, 2009), Leiden algoritması ile.
  - Ortaya çıkan topluluklar, pozitif bağlarla bağlı parçalarına ayrılmıştır.
  - Amaç: "aynı tartışmaya katılanlar" yerine "aynı tarafta duranlar" anlamına gelen kampları bulmak.

### 3.5 Topluluklar arası etkileşim (`src/intercommunity.py`)

**Yönlü oranlar.** A → B, A grubundaki kullanıcıların B grubundaki kullanıcılara yazdığı yanıtlardır. Her yönlü çift için şunlar hesaplanmıştır:
- pozitif, negatif ve nötr yanıt sayıları,
- pozitif ve negatif oranlar.

İki yön ayrı hesaplanmıştır, çünkü ilişkiler asimetrik olabilir.

**Karşılaştırma noktası.** Kullanıcılar arası yanıtların genel olarak %55,2'si negatif, %22,4'ü pozitiftir. Bu nedenle sabit bir eşik (örneğin "%50'den fazla negatif") anlamlı değildir. %60 negatif bir çift bu veride ortalamaya yakın bir çifttir.

**Küçük örneklem kontrolü: Wilson güven aralığı.** Tek bir negatif yanıt %100 negatif oran verir, ama neredeyse hiçbir bilgi taşımaz. %95 Wilson skor aralığının alt sınırı "gerçek oran en az bu kadardır" der ve az veride kendiliğinden düşük kalır:

$$\text{alt sınır} = \frac{\hat p + \frac{z^2}{2n} - z\sqrt{\frac{\hat p(1-\hat p)}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}, \qquad z = 1{,}96$$

Örneğin 1 yanıtın 1'i negatifse ham oran %100'dür, Wilson alt sınırı ise %21'dir.

**Sınıflandırma:**
- **Çatışma:** negatif oranın Wilson alt sınırı > %55,2 (genel negatif oran)
- **İttifak:** pozitif oranın Wilson alt sınırı > %22,4 (genel pozitif oran)
- **Belirsiz:** ikisi de değil. Ya veri yetersizdir ya da çift genel ortalamadan ayırt edilemiyor.

Bütün yanıtlar negatif olsa bile bir çiftin çatışma sayılabilmesi için en az 5 yanıt gerekir.

**İki düzey:**
1. **Louvain toplulukları (41 topluluk).** Görev zincirinin doğal devamıdır. Ancak bu topluluklar pozitif bağlardan kurulduğu için oranları yöntem gereği yanlıdır:
   - Topluluk içi yanıtların %48,6'sı pozitif.
   - Topluluklar arası yanıtların %70,6'sı negatif.

   Bu düzeyde mutlak oranlar değil, çiftler arasındaki farklar yorumlanmalıdır.
2. **Fandom grupları (8 grup + DİĞER).** Etiket, kullanıcının kendi yorumlarında en çok andığı gruptur ve duygudan bağımsızdır. Asıl ittifak/çatışma yorumu bu düzeyde yapılmıştır.

### 3.6 Entegrasyon ve tekrarlanabilirlik (`main.py`)

**Boru hattı.** `main.py` beş aşamayı sırayla çalıştırır ve bütün tabloları ile GEXF dosyalarını yaklaşık 45 saniyede baştan üretir:
- `ag`: ağ inşası
- `merkeziyet`: merkeziyet ölçütleri
- `disa_aktarim`: düğüm tablosu ve GEXF dosyaları
- `topluluk`: topluluk tespiti ve fandom analizi
- `toplulukarasi`: topluluklar arası etkileşim

**Tekrarlanabilirlik önlemleri:**
- Louvain ve Leiden sabit seed (42) ile çalışır.
- networkx'in bazı adımları Python'un metin hash sırasına bağlıdır. Bu yüzden `main.py` kendini `PYTHONHASHSEED=0` ile yeniden başlatır.

**Entegrasyon testi.** Boru hattı boş bir klasöre baştan çalıştırılmış ve çıktıları önceki aşamaların tablolarıyla karşılaştırılmıştır. 27 tablonun 25'i birebir aynı çıkmıştır. Farklı çıkan iki tablo (`network_stats.csv` ve `nodes.csv`), ağ inşası aşamasında Colab'da üretilmiş tablolardır:
- Farklar yalnızca Louvain'e bağlı satırlardadır: Gdir topluluk sayısında ±1-2, modülerlikte üçüncü basamak.
- Bölümleme benzerliği NMI = 0,978'dir.

---

## 4. Bulgular

### 4.1 Duygu dağılımı ve ağ topolojisi

Self-loop dışındaki 9.186 kullanıcılar arası yanıtın dağılımı:

| | Oran |
|---|---|
| Negatif | %55,2 |
| Pozitif | %22,4 |
| Nötr | %22,4 |

Negatif yanıt sayısı pozitifin yaklaşık 2,5 katıdır.

| Metrik | Gdir | Gpos | Gneg |
|---|---|---|---|
| Düğüm | 5.586 | 2.071 | 3.639 |
| Kenar | 6.048 | 1.670 | 3.603 |
| Yoğunluk | 0,0002 | 0,0004 | 0,0003 |
| Karşılıklılık | 0,034 | 0,017 | 0,039 |
| Zayıf bağlı bileşen | 501 | 449 | 474 |
| En büyük bileşen | 3.103 (%55,6) | 402 (%19,4) | 1.057 (%29,1) |
| Ortalama kümeleşme | 0,016 | 0,0055 | 0,014 |
| Derece assortativity | −0,205 | −0,201 | −0,175 |
| Modülerlik (tüm ağ / en büyük bileşen) | 0,933 / 0,903 | 0,980 / 0,900 | 0,943 / 0,884 |

**Yorum:**
- **Ağ çok seyrek ve parçalıdır.**
- **Etkileşimlerin %96'dan fazlası tek yönlüdür.**
- **Ağ üçgenlerle değil, yıldız yapılarıyla şekillenmektedir.** Kümeleşme çok düşüktür ve derece assortativity negatiftir: çok bağlantılı düğümler az bağlantılı düğümlere bağlanmaktadır.
- **Tüm ağdaki modülerlik değerleri yapay olarak yüksektir.** Louvain her kopuk parçayı ayrı bir topluluk saydığı için bu değerler şişer. En büyük bileşendeki değerler (0,88-0,90) daha dürüst bir ölçüdür.

![Gdir: topluluk düzeni, ağırlık ve yön](../figures/Gdir_ag_topluluk.png)

### 4.2 Merkeziyet: iki yoğunlaşma biçimi

Merkeziyet ölçütleri, etkileşimin iki farklı biçimde yoğunlaştığını göstermektedir:

1. **Geniş tepki (PageRank ve in-degree tepesi).**
   - Gdir'de en çok yanıt alan iki kullanıcı 192 ve 167 yanıt almaktadır.
   - Bu kullanıcılar hiç yanıt yazmamaktadır: yalnızca çok tepki çeken ana yorumların sahibidirler.
2. **Yoğun çekirdek (eigenvector ve HITS tepesi).**
   - Bu çekirdekteki bir kullanıcının aldığı 122 yanıtın 105'i (%86) yalnızca iki kullanıcıdan gelmektedir.
   - Bu yanıtların çoğu negatiftir (56 yanıttan 37'si, 49 yanıttan 32'si).
   - Bu tablo, birkaç kullanıcının tek bir hedefe tekrar tekrar yazdığı ısrarlı bir çatışma çekirdeğine işaret etmektedir.

**Betweenness** çoğu düğümde sıfırdır, çünkü kullanıcıların büyük kısmı ya yalnızca yanıt yazmakta ya da yalnızca yanıt almaktadır. Köprü rolü, hem yazıp hem alan az sayıda kullanıcıda görülmektedir.

**Yorumlarken dikkat:** Yüksek in-strength "mağdur", yüksek out-strength "saldırgan" anlamına gelmez. Bu kullanıcılar için "linç hedefi adayı" ve "yoğun negatif etkileşim çekirdeği" gibi temkinli ifadeler kullanılmıştır.

### 4.3 Topluluklar: tartışma merkezli yapılar

**Genel yapı:**
- Gpos'ta Louvain 463 topluluk bulmuştur (Q = 0,980). Bunların çoğu 2-3 kişilik kopuk parçalardır.
- 10 ve üzeri üyeli 41 topluluk, Gpos kullanıcılarının %45,5'ini kapsamakta ve toplam modülerliğin %58'ini oluşturmaktadır.

**Topluluk türleri:**

| Tür | Topluluk | Kullanıcı | Ort. negatif yorum oranı |
|---|---|---|---|
| Tek fandom içi | 19 | 395 | %38,7 |
| Fandomlar arası karşılaştırma | 12 | 314 | %34,6 |
| Genel (K-pop'a ve dinleyicisine bakış) | 10 | 233 | %45,1 |

![Topluluk × fandom anahtar kelimesi ısı haritası](../figures/topluluk_fandom_isi_haritasi.png)

**Bulgular:**
- **Topluluklar tartışma merkezlidir.** Toplulukların yarısı 1-2 videoda yorum yapan kullanıcılardan oluşmaktadır. Pozitif bağ, aynı tartışmada aynı tarafı tutan kullanıcılar arasında kurulmaktadır.
- **Pozitif ağın topluluklarında bile negatif dil yaygındır.** Üyelerin yorumlarının ortalama %39'u negatiftir. Bu oran NewJeans/HYBE anlaşmazlığı etrafındaki iki toplulukta %72 ve %66'ya çıkmaktadır. Kullanıcılar kendi taraflarıyla pozitif, karşı tarafla negatif etkileşime girmektedir.
- **Ağın merkezi genel tartışmalardan oluşur, fandom çatışmaları ayrı adalardadır.** Ağın en büyük bileşeni ağırlıklı olarak K-pop'un genel algısına dair tartışmalardan oluşmaktadır. Belirli fandom çatışmaları ise ağın geri kalanından kopuk bileşenlerde yer almaktadır. Örnekler: NewJeans-HYBE, ship tartışmaları, TWICE ile BLACKPINK karşılaştırması.

### 4.4 Fandom assortativity ve kamplar

| Ağ | Aynı grup kenar payı | r | Video içi permütasyonda beklenen r | z |
|---|---|---|---|---|
| Gdir | %76,0 | 0,689 | 0,495 | 10,3 |
| Gpos | %74,4 | 0,663 | 0,493 | 7,4 |
| Gneg | %78,2 | 0,710 | 0,545 | 7,4 |

Üç ağda da p < 0,001.

**Yorum:**
- **Kullanıcılar ağırlıklı olarak kendi grubunu konuşanlarla etkileşime girmektedir.**
- **Bu etki video bağlamından bağımsızdır.** Kullanıcıların aynı videonun altında bulunmasından gelen benzerlik ayıklandığında bile r beklenenden 0,17-0,19 yüksek kalmaktadır.
- **Negatif ağın assortativity'si pozitif ağınkinden düşük değildir.** Negatif yanıtlar da çoğunlukla aynı grup hakkında konuşanlar arasındadır. Kutuplaşma "fandom A, fandom B'ye karşı" biçiminden çok **aynı grup etrafında taraf tutma** biçimindedir.

**İşaretli topluluk tespitinin sonuçları:**
- 26 kamp bulunmuştur. Bunların 25'i bir Louvain topluluğuyla örtüşmektedir. Bu, fandom topluluklarının yöntemden bağımsız olarak sağlam olduğunu gösterir.
- Negatif ağırlığın yalnızca %0,9'u iki kamp arasındadır.
- Negatif ağırlığın %72'si hiçbir destek grubuna ait olmayan kullanıcılardan gelmektedir. Kamplar negatif ağırlığın %6'sını yazıp %22'sini almaktadır.
- Sonuç olarak kutuplaşma, örgütlü kampların çatışmasından çok bağlantısız bireylerin fandom gruplarına yönelik negatif tepkisi biçiminde ortaya çıkmaktadır.

### 4.5 Topluluklar arası ittifak ve çatışma

#### Fandom grupları düzeyi

Her iki ucu etiketli 3.392 yanıt vardır: grup içi 2.575, gruplar arası 817.

| Yön | n | Pozitif | Negatif | Pozitif Wilson alt | Negatif Wilson alt | İlişki |
|---|---|---|---|---|---|---|
| NewJeans → BTS | 44 | %7 | %84 | %2 | %71 | **çatışma** |
| BTS → NewJeans | 68 | %13 | %78 | %7 | %67 | **çatışma** |
| NewJeans → NewJeans | 291 | %13 | %75 | %10 | %69 | **çatışma** |
| BLACKPINK → BTS | 168 | %30 | %42 | %24 | %35 | **ittifak** |
| BTS → BLACKPINK | 137 | %27 | %45 | %20 | %37 | belirsiz |
| BLACKPINK → TWICE | 41 | %44 | %17 | %30 | %9 | **ittifak** |
| TWICE → BLACKPINK | 48 | %33 | %46 | %22 | %33 | belirsiz |
| BTS → Stray Kids | 70 | %34 | %49 | %24 | %37 | **ittifak** |
| Stray Kids → BTS | 38 | %18 | %61 | %9 | %45 | belirsiz |
| Stray Kids → Stray Kids | 285 | %33 | %40 | %28 | %35 | **ittifak** |

![Fandom grupları arası ittifak ve çatışma ısı haritası](../figures/fandom_ittifak_catisma_isi_haritasi.png)

1. **En net çatışma ekseni NewJeans ↔ BTS'tir ve iki yönde de çatışmadır.** Wilson alt sınırları (%71 ve %67) genel oranın (%55) belirgin biçimde üzerindedir. İki grup da HYBE'a bağlıdır ve bu eksen HYBE-ADOR anlaşmazlığıyla örtüşmektedir.
2. **NewJeans kendi içinde de çatışmalıdır.** Anlaşmazlığın iki tarafı da NewJeans'i konuşmaktadır. Bu, 4.4'teki "aynı grup etrafında taraf tutma" bulgusunu doğrular.
3. **İlişkiler asimetriktir:**
   - BLACKPINK'i konuşanlar BTS'i ve TWICE'ı konuşanlara görece olumlu yanıt verirken ters yönde bu eğilim görülmemektedir.
   - BTS'i konuşanlar Stray Kids'i konuşanlara ittifak düzeyinde olumludur. Ters yönde yanıtların %61'i negatiftir. Ancak n = 38 olduğu için bu yön Wilson kontrolünde belirsiz kalmaktadır.
4. **Stray Kids, büyük gruplar arasında kendi içinde en olumlu gruptur.**

![Fandom grupları arası yönlü ağ](../figures/fandom_ittifak_catisma_ag.png)

#### Louvain toplulukları düzeyi

**Wilson kontrolünün etkisi:**
- Topluluklar arasında yalnızca 245 yanıt vardır ve bunlar 84 yönlü çifte dağılmaktadır.
- Çiftlerin 53'ünde en fazla 2 yanıt bulunmaktadır. Medyan 2 yanıttır.
- Ham orana göre 36 çift %100 negatif görünmektedir.
- Wilson alt sınırı uygulandığında yalnızca **4 çift** çatışma olarak kalmaktadır:

| Yön | Etiketler | n | Negatif | Negatif Wilson alt |
|---|---|---|---|---|
| 9 → 17 | NewJeans/HYBE → NewJeans/HYBE | 29 | 27 | %78 |
| 17 → 9 | NewJeans/HYBE → NewJeans/HYBE | 8 | 8 | %68 |
| 2 → 11 | Genel K-pop → Genel K-pop | 6 | 6 | %61 |
| 19 → 11 | BTS (ARMY) → Genel K-pop | 5 | 5 | %57 |

![Ham oran ile Wilson alt sınırına göre sıralama](../figures/toplulukarasi_wilson_etkisi.png)

**En güçlü çatışma: topluluk 9 ile 17 arası.**
- Topluluk etiketlemesinde ikisi de "NewJeans / HYBE" olarak görünmektedir.
- Aralarındaki yanıtlar okunduğunda farklı taraflarda oldukları görülmektedir. Topluluk 9 ağırlıklı olarak NewJeans'i, topluluk 17 ağırlıklı olarak HYBE ve sözleşme tarafını savunmaktadır (iki tarafta da istisnalar vardır).
- Yani topluluklar arası analiz, etiketin tek başına gösteremediği bir ayrımı ortaya çıkarmaktadır: bu iki topluluk **aynı anlaşmazlığın iki karşıt tarafıdır**.

![Louvain toplulukları arası yönlü ağ](../figures/toplulukarasi_ag.png)

---

## 5. Tartışma

Bulgular birlikte değerlendirildiğinde kutuplaşma üç biçimde ortaya çıkmaktadır:

1. **Dağınık toplu tepki.**
   - Çok tepki çeken ana yorumların altında, birbirini tanımayan çok sayıda kullanıcı tek seferlik ve çoğunlukla negatif yanıtlar yazmaktadır.
   - Göstergeleri: yıldız yapısı, düşük karşılıklılık, PageRank tepesi.
   - Negatif ağırlığın büyük kısmı bu kullanıcılardan gelmektedir. Bunlar hiçbir destek grubuna ait olmayan "yalnız" kullanıcılardır.
2. **Aynı konu etrafında taraf tutma.**
   - Fandom kutuplaşması büyük ölçüde iki ayrı fandom arasında değil, aynı grup ya da anlaşmazlık etrafında yaşanmaktadır.
   - Göstergeleri: negatif ağda yüksek fandom assortativity, NewJeans içi çatışma, topluluk 9 ve 17'nin karşıtlığı.
3. **Seçici gruplar arası çatışma ve ittifak.**
   - Gruplar arası ilişkiler hem seçici hem asimetriktir: en belirgin çatışma NewJeans ↔ BTS ekseninde, ittifaklar BLACKPINK ↔ TWICE ve BTS → Stray Kids yönündedir.
   - Bu ilişkiler, sektördeki somut olaylarla (HYBE-ADOR anlaşmazlığı) örtüşmektedir.

**Yöntemsel çıkarım.** Bu tür seyrek ve parçalı verilerde ham oranlar yanıltıcıdır. Topluluklar arası çiftlerin yarısı en fazla iki yanıta dayanmaktadır. Wilson alt sınırı olmadan yapılacak bir ittifak/çatışma haritası, gürültüyü bulgu gibi gösterecektir.

---

## 6. Ön bildirimden farklar

1. **Düğüm tanımı.** Ağ kullanıcıdan kullanıcıya kurulmuştur. Fandom bilgisi iki düzeyde eklenmiştir:
   - Louvain topluluklarına keşifsel fandom etiketi verilmiştir.
   - Her kullanıcıya en çok andığı grup etiket olarak verilmiştir.
2. **Assortativity.** Ön bildirimdeki fandom eş seçimliliği hesaplanmıştır (4.4). Ağ inşası aşamasında hesaplanan derece assortativity'si (4.1) bundan ayrı bir ölçüdür.
3. **Kenar ağırlığı.** Ön bildirimdeki "yanıt sayısı ve duygu yoğunluğu" tanımı `W`, `W+` ve `W−` ağırlıklarıyla somutlaştırılmıştır.
4. **Ek analizler.** İşaretli topluluk tespiti ve iki düzeyli (Louvain ve fandom) ittifak/çatışma analizi görev tanımının ötesinde eklenmiştir.

---

## 7. Sınırlılıklar

- **Duygu etiketleri model çıktısıdır (BERTurk).**
  - Etiketlerin doğruluğu bu çalışmada yeniden ölçülmemiştir. Örnek yorumlarda yanlış etiketlenmiş yorumlar görülmüştür.
  - Wilson aralığı yalnızca örneklem belirsizliğini hesaba katar, etiket hatalarını kapsamaz.
- **Yanıtlar bağımsız değildir.** Aynı kişinin aynı kişiye yazdığı çok sayıda yanıt n'yi şişirebilir. Gerçek belirsizlik, Wilson aralığının gösterdiğinden biraz geniştir.
- **Hedef kullanıcı daima ana yorum sahibidir.** YouTube'un düz yanıt yapısı nedeniyle yanıtların kime yazıldığı her zaman ana yorum sahibi olarak alınmıştır. "Yanıta yanıt" zincirleri ağa yansımamaktadır.
- **Louvain düzeyindeki mutlak oranlar yanlıdır.** Topluluklar pozitif bağlardan kurulduğu için topluluk içi oranlar pozitife, topluluklar arası oranlar negatife kayar.
- **Fandom etiketleri kesin fan aidiyetini göstermez.**
  - Kullanıcı etiketi "en çok konuşulan grup"tur. Bir grubu eleştiren kullanıcı da o grubu anar.
  - Topluluk etiketleri keşifseldir ve elle verilmiştir.
- **Ağ çok parçalıdır.** Modülerlik ve spektral ölçütler (eigenvector, HITS) dikkatle yorumlanmalıdır.
- **Veri genellenemez.** Veri, seçilen 56 videonun Türkçe yorumlarıyla sınırlıdır. Sonuçlar K-pop topluluklarının tamamına genellenemez.

---

## 8. Tekrarlanabilirlik

```
pip install -r requirements.txt
# data/sentiment_results.csv dosyasını data/ altına koyun (depoda yoktur)
python main.py
```

- **Kurulum:** Gerekli paketler ve sürümleri `requirements.txt` dosyasındadır (Python 3.12 ile denenmiştir).
- **Grafikler:** Bu rapordaki grafikler not defterlerinde üretilmiştir:
  - `Ag_Insasi_ve_Merkeziyet_Analizi.ipynb`
  - `Louvain_TFIDF_Fandom_Analizi.ipynb`
  - `Topluluklar_Arasi_Etkilesim_ve_Entegrasyon.ipynb`
- **Ayrıntılar:** Her aşamanın yöntem ayrıntıları ve tam tabloları ilgili `*_Devir_Notu.md` dosyasındadır.
- **Bilinen fark:** Ağ inşası aşamasındaki Louvain sayıları (Gdir 537, Gpos 463, Gneg 508 topluluk) Colab'da üretilmiştir. Yerel çalıştırmada bu sayılar ±1-2 farklı çıkabilir (bkz. 3.6). Diğer bütün tablolar birebir aynı üretilmektedir.

---

## 9. Sonuç

K-pop içerikli Türkçe YouTube yorumlarında kullanıcılar arası etkileşim baskın biçimde negatif ve tek yönlüdür. Kutuplaşmanın üç biçimi vardır:
- Ağırlıklı biçim: bağlantısız bireylerin dağınık negatif tepkileri.
- Aynı grup ya da anlaşmazlık etrafında taraf tutma.
- Az sayıda belirgin gruplar arası çatışma ekseni. En güçlüsü NewJeans ↔ BTS ekseninde, HYBE-ADOR anlaşmazlığı etrafındadır.

Destekleşen fandom kampları birbiriyle neredeyse hiç çatışmamaktadır. Kamplar negatif etkileşimin kaynağından çok hedefidir.

Seyrek ve parçalı bu yapıda topluluklar arası ilişkilerin güvenilir biçimde sınıflandırılabilmesi için küçük örneklem kontrolü gereklidir. Wilson alt sınırı, ham oranla %100 negatif görünen 36 topluluk çiftinden yalnızca 4'ünün gerçek çatışma olarak sınıflandırılabileceğini göstermiştir.

---

## Ek: Görev tanımındaki dosya adları ve depodaki karşılıkları

| Görev tanımı | Depodaki dosya |
|---|---|
| `src/interaction_analysis.py` | `src/intercommunity.py` (oranlar, Wilson, sınıflandırma) |
| `src/visualization.py` | `src/intercommunity.py` içindeki çizim fonksiyonları (`alliance_conflict_heatmaps`, `wilson_effect_plot`, `meta_network`). Ağ görselleri not defterlerinde. |
| `main.py` | `main.py` |
| `outputs/tables/community_interactions.csv` | `outputs/tables/intercommunity_fandom_rates.csv`, `intercommunity_louvain_rates.csv`, `intercommunity_fandom_asymmetry.csv`, `intercommunity_baseline.csv` |
| `outputs/graphs/02_heatmaps.png` | `outputs/figures/fandom_ittifak_catisma_isi_haritasi.png` |
| `outputs/graphs/03_networks.png` | `outputs/figures/fandom_ittifak_catisma_ag.png`, `toplulukarasi_ag.png`, `Gdir_ag_topluluk.png` |
| `outputs/reports/final_report.md` | bu dosya |
