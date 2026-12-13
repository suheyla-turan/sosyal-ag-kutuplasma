# Louvain Topluluk Tespiti ve TF-IDF Fandom Analizi: Devir Notu

**Proje:** Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi (BLM4150)
**Bu bölümün sorumlusu:** 5. üye, Louvain topluluk tespiti ve TF-IDF fandom analizi
**Girdi:** `data/sentiment_results.csv` ve ağ inşası bölümünün kodu (`src/network_construction.py`). Ağ aynen o bölümdeki gibi kuruldu.
**Bu belge kimin için:** Raporu ve sunumu hazırlayacak arkadaşlar. Kod okumadan kullanabilmeniz için yazıldı.

---

## 1. Dosyalar

| Yol | İçerik |
|---|---|
| `Louvain_TFIDF_Fandom_Analizi.ipynb` | Çalıştırılmış not defteri. Bütün tablolar ve grafikler içinde görünür. |
| `src/community_analysis.py` | Louvain, γ testi, modülerlik katkısı, TF-IDF, etiketleme fonksiyonları |
| `outputs/tables/louvain_resolution_sweep.csv` | γ duyarlılık testi (5 seed ortalaması) |
| `outputs/tables/louvain_resolution_sweep_runs.csv` | γ testi, her seed ayrı satır |
| `outputs/tables/louvain_resolution_adjacent_nmi.csv` | Ardışık γ değerleri arasında bölümleme benzerliği |
| `outputs/tables/community_membership.csv` | Kullanıcı → topluluk (2.071 kullanıcı) |
| `outputs/tables/community_modularity_contributions.csv` | Her topluluğun modülerlik katkısı (463 topluluk) |
| `outputs/tables/community_tfidf_top_terms.csv` | Her topluluğun en ayırt edici 15 terimi |
| `outputs/tables/community_fandom_keywords.csv` | Her toplulukta fandom anahtar kelimelerinin dağılımı |
| `outputs/tables/community_sample_comments.csv` | Her topluluktan 3 örnek yorum |
| `outputs/tables/community_fandom_labels.csv` | **Ana tablo:** 41 topluluk, etiket, tür, güven ve temel sayılar |
| `outputs/tables/user_fandom_group_labels.csv` | Kullanıcı → en çok andığı grup (fandom assortativity için) |
| `outputs/tables/fandom_assortativity.csv` | Gdir / Gpos / Gneg için fandom assortativity ve permütasyon testleri |
| `outputs/tables/fandom_mixing_matrix.csv` | Grup → grup kenar sayıları (Gpos ve Gneg) |
| `outputs/figures/fandom_karisim_matrisi.png` | Fandom karışım matrisi (Gpos ve Gneg) |
| `outputs/tables/signed_membership.csv` | İşaretli yöntem: kullanıcı → topluluk ve rol (kamp / küçük grup / yalnız) |
| `outputs/tables/signed_camps.csv` | 26 kamp, Gpos topluluklarıyla örtüşme ve devralınan etiket |
| `outputs/tables/signed_camp_conflicts.csv` | Kamp ↔ kamp negatif bağlar |
| `outputs/tables/signed_partition_comparison.csv` | İşaretsiz, Gpos ve işaretli bölümlemenin karşılaştırması |
| `outputs/tables/signed_weight_flow.csv`, `signed_negative_direction.csv` | Negatif ağırlığın hangi roller arasında ve hangi yönde aktığı |
| `outputs/tables/signed_resolution_sensitivity.csv` | İşaretli yöntemde γ ve seed duyarlılığı |
| `outputs/figures/isaretli_bolumleme_karsilastirma.png` | Üç bölümlemenin karşılaştırması |
| `outputs/figures/louvain_resolution_duyarlilik.png` | γ testi grafiği |
| `outputs/figures/louvain_modulerlik_katkisi.png` | Topluluk başına modülerlik katkısı |
| `outputs/figures/topluluk_fandom_isi_haritasi.png` | Topluluk × fandom anahtar kelimesi ısı haritası |
| `outputs/graphs/Gpos_louvain.gexf` | Gephi için Gpos. Düğümlerde `community`, `fandom_label`, `community_type` öznitelikleri var. |

Gizlilik: Kullanıcı kimlikleri anonimdir (`u_...`). Örnek yorumlarda hitap edilen kişinin görünen adı geçebilir. **Bir yorumu rapora ya da sunuma almadan önce içinde isim olup olmadığına bakın.**

---

## 2. Ne yapıldı

1. **Ağ:** Pozitif ağ Gpos kullanıldı (2.071 kullanıcı, 1.670 yönlü kenar, ağırlık `W+`). Louvain yönsüz ağda çalıştığı için iki yöndeki ağırlıklar toplandı. Pozitif ağ seçildi çünkü pozitif yanıt (destek, katılma, övgü) aynı tarafta duran kullanıcıları birbirine bağlar.
2. **γ testi:** γ = 0,25 / 0,5 / 0,75 / 1 / 1,25 / 1,5 / 2 / 3 değerlerinin her biri 5 farklı seed ile denendi. Test hem tüm Gpos'ta hem de yalnızca en büyük bileşende yapıldı.
3. **Üyelik ve katkı:** γ = 1 ve seed 42 ile her kullanıcının topluluğu ve her topluluğun modülerliğe katkısı hesaplandı:
   Q_c = L_c / m − γ · (d_c / 2m)²
   Burada L_c topluluk içi kenar ağırlığı, d_c üyelerin toplam derecesi, m ağın toplam kenar ağırlığı.
4. **TF-IDF:** 10 ve üzeri üyesi olan her topluluk tek bir doküman yapıldı. Doküman, üyelerin veri setinde yazdığı bütün yorumlardan oluşuyor. Ayarlar şunlar:
   - Sublinear TF, 1-2 gram
   - Türkçe stopword listesi
   - `max_df = 0,8`: toplulukların %80'inden fazlasında geçen terimler atıldı.
   - Bir terimin ayırt edici sayılması için toplulukta en az 2 farklı kullanıcı tarafından yazılmış olması gerekiyor.
   - Yorumlarda hitap edilen kullanıcı adları terim listesinden çıkarıldı.
5. **Etiketleme:** 41 topluluğun her biri üç kaynağa birlikte bakılarak elle etiketlendi: ayırt edici terimler, `matched_keywords` fandom kelimeleri ve örnek yorumlar.
6. **Fandom assortativity:** Her kullanıcıya kendi yorumlarında en çok andığı grup etiket olarak verildi (JENNIE, LISA, BLINK → BLACKPINK gibi). Gdir, Gpos ve Gneg için Newman r katsayısı hesaplandı ve iki permütasyon testiyle (serbest, video içi; 1000'er tekrar) karşılaştırıldı.
7. **İşaretli topluluk tespiti (ek analiz):** Pozitif ve negatif bağlar birlikte kullanıldı (işaretli modülerlik, Traag & Bruggeman 2009; Leiden ile, γ = 1). Topluluklar pozitif bağlarla bağlı parçalarına ayrıldı (gerekçe 3.6'da).

---

## 3. Sonuçlar

### 3.1 γ seçimi: γ = 1

| γ | Topluluk sayısı (tümü) | 10+ üyeli topluluk | Standart Q (tümü) | Standart Q (en büyük bileşen) | Seed kararlılığı (NMI, en büyük bileşen) |
|---|---|---|---|---|---|
| 0,25 | 455 | 33 | 0,976 | 0,883 | 0,989 |
| 0,5 | 459 | 37 | 0,979 | 0,895 | 0,996 |
| 1,0 | 463 | 40 | **0,980** | **0,900** | 0,992 |
| 1,5 | 466 | 42 | 0,980 | 0,900 | 0,989 |
| 3,0 | 473 | 45 | 0,978 | 0,889 | 0,996 |

**γ = 1 neden seçildi:**
- Standart modülerlik γ = 1 civarında en yüksek değeri alıyor.
- Farklı seed'ler aynı sonucu veriyor (NMI ≈ 0,99).
- γ 1 ile 1,5 arasında değişince bölümleme neredeyse aynı kalıyor (ardışık NMI ≈ 0,99). Yani sonuç γ'nın tam değerine bağlı değil.

**Not:** Tüm ağda topluluk sayısı γ'ya çok az tepki veriyor (455 ile 473 arası). Bunun nedeni, toplulukların çoğunun zaten 2-3 kişilik kopuk parçalar olması. γ yalnızca en büyük bileşenin nasıl bölündüğünü değiştiriyor.

### 3.2 Topluluk yapısı

- Toplam **463 topluluk**, Q = 0,980. Topluluk katkılarının toplamı toplam Q'ya eşit çıktı. Bu bir doğruluk kontrolüdür.
- **10 ve üzeri üyeli 41 topluluk** analiz edildi. Bu topluluklarda 942 kullanıcı var (Gpos'un %45,5'i) ve toplam Q'nun %58'ini oluşturuyorlar.
- Bu 41 topluluğun 23'ü ağın geri kalanından tamamen kopuk, yani dışarıya hiç bağı yok (conductance = 0).
- En büyük bileşen (402 kullanıcı) 12 topluluğa bölünüyor. Bileşen içi modülerlik 0,884.
- Modülerliğin yüksek çıkmasının nedeni büyük ölçüde ağın parçalı olması. Ağ inşası bölümündeki uyarı burada da geçerli.

### 3.3 Fandom etiketleri

| Tür | Topluluk | Kullanıcı | Q payı | Ort. negatif yorum oranı | Ort. video sayısı |
|---|---|---|---|---|---|
| Fandom (tek fandom içi) | 19 | 395 | %23,8 | %38,7 | 3,1 |
| Fandomlar arası (iki fandom karşılaştırması) | 12 | 314 | %21,5 | %34,6 | 2,9 |
| Genel (K-pop'a ve dinleyicisine bakış) | 10 | 233 | %13,0 | %45,1 | 1,5 |

Etiketlerin güvenine göre dağılım: 26 yüksek, 13 orta, 2 düşük (topluluk 22 ve 25).

**Örnekler (tam liste `community_fandom_labels.csv` dosyasında):**

| No | Etiket | Konu | Üye |
|---|---|---|---|
| 0 | BTS / EXO | Vokal yeteneği tartışması (Jungkook, EXO vokalleri) | 88 |
| 2 | Genel K-pop | K-pop ve Türkçe pop karşılaştırması | 44 |
| 3 | BTS (ARMY) | BTS skandal iddiaları ve özür tartışması | 43 |
| 4 | Stray Kids (STAY) | Stray Kids'in cover/yarışma üzerinden savunulması | 40 |
| 9 | NewJeans / HYBE | NewJeans, HYBE ve Min Hee-jin anlaşmazlığı | 32 |
| 12 | BangtanPink / Taekook | Ship çatışması | 31 |
| 13 | BLACKPINK (Lisa) ve TWICE | Victoria's Secret sahnesi karşılaştırması | 24 |
| 18 | KATSEYE | Manon ve Lara üzerinden ırkçılık tartışması | 18 |
| 36 | TWICE ve BLACKPINK | En başarılı kız grubu tartışması | 10 |

### 3.4 Önemli bulgular

1. **Topluluklar kalıcı fandomlardan çok tartışma merkezli.** Toplulukların yarısı 1-2 videoda, dörtte üçü en fazla 3 videoda yorum yapan kullanıcılardan oluşuyor. Pozitif bağ genellikle aynı tartışmada aynı tarafı tutan kullanıcılar arasında kuruluyor. Örneğin NewJeans-HYBE anlaşmazlığında NewJeans'i savunanlar bir topluluk oluşturuyor.
2. **Pozitif ağdaki topluluklarda bile negatif dil yaygın.** Topluluk üyelerinin yorumlarının ortalama %39'u negatif. En yüksek oranlar:
   - Topluluk 9, NewJeans/HYBE: %72
   - Topluluk 17, NewJeans/HYBE: %66
   - Topluluk 38, genel: %66
   - Topluluk 3, BTS skandal: %62

   Kullanıcılar kendi taraflarındakilerle pozitif, karşı tarafla negatif etkileşime giriyor. Bu, kutuplaşma bulgusunu destekler.
3. **Barışçıl topluluklar da var.** Bunlar bir grubu birlikte öven küçük kümeler:
   - Topluluk 34, TWICE yeni fanları: pozitif oranı %93, negatif yorum yok
   - Topluluk 24, Felix'in sesi: pozitif oranı %81
   - Topluluk 4, Stray Kids savunması: pozitif oranı %68
4. **Ağın merkezi genel tartışmalardan oluşuyor, fandom çatışmaları ayrı adalarda.** En büyük bileşendeki 12 topluluğun 6'sı "genel" türde, yani K-pop'un ve dinleyicilerinin toplumda nasıl görüldüğünü tartışıyor. Kalanların çoğu BTS etrafında. Buna karşılık NewJeans/HYBE, ship çatışmaları ve TWICE ile BLACKPINK karşılaştırmaları ağın geri kalanından kopuk ayrı bileşenler. Bu, fandom kutuplaşmasının tek bir büyük ağda değil, birbirinden kopuk tartışma adalarında yaşandığını gösteriyor.

### 3.5 Fandom assortativity

**Ne ölçer?** Kullanıcıların kendi grubunu konuşanlarla mı, başka grupların kitlesiyle mi etkileşime girdiğini. r ≈ 1 ise herkes kendi grubuyla etkileşiyor, r ≈ 0 ise grup belirleyici değil, r < 0 ise kullanıcılar daha çok başka gruplarla etkileşiyor.

**Neden hesaplandı?** Ön bildirim fandom etiketine göre eş seçimlilik öngörüyordu, ağ inşası bölümü yalnızca derece assortativity'yi hesaplayabilmişti. Ayrıca Gpos ve Gneg ayrı hesaplanınca kutuplaşmanın biçimi görülebiliyor: negatif etkileşim başka fandomlara mı yöneliyor, yoksa aynı grup etrafında mı yaşanıyor?

**Etiket neden Louvain'den alınmadı?** Topluluklar Gpos'un kendi bağlarından çıktığı için aynı ağda assortativity'leri kendiliğinden yüksek çıkardı (döngüsel olurdu). Bu yüzden her kullanıcının kendi yorumlarındaki grup adları kullanıldı. 5.677 kullanıcının 2.626'sı (%46) etiketlendi.

| Ağ | Etiketli kenar | Aynı grup kenar payı | r | Video içi permütasyonda beklenen r | Fark | z |
|---|---|---|---|---|---|---|
| Gdir | 2.109 | %76,0 | 0,689 | 0,495 | +0,194 | 10,3 |
| Gpos | 661 | %74,4 | 0,663 | 0,493 | +0,170 | 7,4 |
| Gneg | 1.218 | %78,2 | 0,710 | 0,545 | +0,165 | 7,4 |

Etiketler rastgele dağıtılınca r ≈ 0 çıkıyor. Üç ağda da p < 0,001.

**Yorum:**
1. **Ağ güçlü biçimde fandom-assortatif.** Kenarların dörtte üçü aynı grubu konuşan kullanıcılar arasında.
2. **Bunun büyük kısmı video bağlamından geliyor, ama tamamı değil.** Her video belirli bir grup hakkında olduğundan, etiketler yalnızca aynı video içinde karıştırıldığında da r ≈ 0,5 çıkıyor. Gözlenen r bunun 0,17-0,19 üstünde. Yani aynı videonun altında bile kullanıcılar kendi grubunu konuşanlara yanıt vermeyi tercih ediyor.
3. **Negatif etkileşim de grup içinde.** Gneg'in r'si Gpos'unkinden düşük değil. Negatif yanıtlar çoğunlukla başka grubun kitlesine değil, aynı grup hakkında konuşanlara gidiyor: aynı grubun hayranı ile eleştirmeni arasında ya da fandomun kendi içinde. Kutuplaşma "fandom A, fandom B'ye karşı" biçiminden çok, **aynı grup etrafında taraf tutma** biçiminde.
4. **Gruplar arası negatif eksenler:**
   - BTS ↔ BLACKPINK: 87 negatif kenar (aynı eksende 73 pozitif kenar da var)
   - BTS ↔ NewJeans: 67 negatif, 11 pozitif kenar. Her iki grup da HYBE'a bağlı ve bu eksen HYBE-ADOR anlaşmazlığıyla örtüşüyor.
   - BTS ↔ Stray Kids: 30 negatif kenar
   - TWICE ↔ BLACKPINK: 18 negatif kenar. Bu eksende pozitif bağ (26) negatiften fazla.

**Sınırlılık:** Etiket "kullanıcının en çok konuştuğu grup"tur. Bir grubu eleştiren kullanıcı da o grubu anar. Ölçülen şey kesin fan aidiyetine göre değil, **konuşulan gruba göre** eş seçimliliktir.

### 3.6 İşaretli (signed) topluluk tespiti (ek analiz)

**Neden?** Louvain bağı "yakınlık" olarak okuduğu için yalnızca Gpos'ta çalıştırıldı. Bu yüzden negatif bağların bilgisi topluluk tespitine girmedi. İşaretli yöntem iki bilgiyi birlikte kullanır: pozitif bağlar topluluğun içinde, negatif bağlar topluluklar arasında olsun. Bulunan topluluklar doğrudan **kamp** anlamına gelir: kendi içinde destekleşen, diğerleriyle çatışan gruplar.

**Yöntem:**
- İşaretli modülerlik (Traag & Bruggeman, 2009), `leidenalg` ile optimize edildi. Leiden, Louvain'in geliştirilmiş hâlidir. γ = 1, seed 42.
- 4.620 kullanıcı ve 4.731 kullanıcı çifti var. Yalnızca nötr yanıtlaşan çiftler çıkarıldı.
- **Düzeltme:** Yöntemin karşılaştırma modeli, çok negatif yanıt yazan kullanıcıları aralarında bağ olmasa da tek topluluğa topluyordu. Düzeltme öncesi en büyük topluluk 106 kişiydi, ama pozitif bağlarla 18 ayrı parçadan oluşuyordu ve üyeleri ortalamanın 3,7 katı negatif yanıt yazmıştı. Bu yüzden her topluluk pozitif bağlarla bağlı parçalarına ayrıldı.
- **Terimler:** **Kamp** = 10 ve üzeri üye. **Küçük grup** = 2-9 üye. **Yalnız** = tek kişilik topluluk (%89'unun hiç pozitif bağı yok).

**Kararlılık:** Seed'ler arası NMI ≈ 0,998. γ = 0,5, 1 ve 2 değerlerinde kamp sayısı 25-27 arasında.

| Bölümleme | Pozitif ağırlığın içeride kalan payı | Negatif ağırlığın topluluklar arasına düşen payı | Uyumsuzluk (frustration) |
|---|---|---|---|
| Louvain, tüm etkileşim (işaretsiz) | %97 | %4 | 0,739 |
| Louvain, Gpos (bu bölüm) | %99 | %75* | 0,190 |
| İşaretli | %79 | %98 | 0,067 |

\* Gpos'ta olmayan kullanıcılar tek kişilik sayıldığı için kısmen yapay.

**Negatif ağırlık kimden kime gidiyor?**

| Yanıt yazan → yanıt alan | Kamp | Küçük grup | Yalnız |
|---|---|---|---|
| Kamp | %1,6 | %2,0 | %2,4 |
| Küçük grup | %2,6 | %8,1 | %10,8 |
| Yalnız | %17,6 | %25,1 | %29,7 |

**Yorum:**
1. **İşaretsiz yöntem çatışanları aynı topluluğa koyuyor.** Tüm etkileşimde Louvain, negatif ağırlığın %96'sını topluluk içinde bırakıyor. O topluluklar "aynı tarafta olanlar" değil, "aynı tartışmaya katılanlar".
2. **Louvain sonuçları doğrulandı.** 26 kampın 25'i bir Gpos topluluğuyla en az %50 örtüşüyor (ortalama %91). Negatif bağlar da hesaba katılınca aynı grupların çıkması, fandom topluluklarının sağlam olduğunu gösteriyor.
3. **Kamplar birbiriyle neredeyse hiç kavga etmiyor.** Negatif ağırlığın yalnızca %0,9'u iki kamp arasında. En belirgin kamp-kamp çatışması vokal tartışmasının iki tarafı arasında: Jungkook/BTS vokalleri kampı ↔ Rosé/EXO vokalleri kampı (11 kullanıcı çifti).
4. **Negatif etkileşimin kaynağı bağlantısız bireyler.** Negatif ağırlığın %72'sini hiçbir destek grubuna ait olmayan "yalnız" kullanıcılar yazıyor. Kamplar negatif ağırlığın %6'sını yazıyor, %22'sini alıyor. Destekleşen fandom grupları saldıran değil, çoğunlukla saldırı alan taraf.

**Sınırlılıklar:**
- Kamplar toplam 515 kullanıcı (işaretli ağın %11'i). Çoğu kullanıcı tek yanıt yazmış.
- "Yalnız" kullanıcıların başka videolarda destek bağları olabilir. Veri 56 videoyla sınırlı.
- Örnek yorumlarda duygu modelinin hataları görülüyor (örneğin "haklisin" negatif etiketlenmiş). Kamp-kamp çatışmaları az sayıda olduğu için bundan etkilenebilir.
- Görevdeki Louvain analizi değişmedi. Bu bölüm görev tanımının dışında bir ek analizdir.

---

## 4. Ön bildirimle ilişki

- **Fandom bazlı düğüm etiketi:** Ağ inşası bölümünün devir notunda "fandom etiketi yok" diye belirtilen eksik bu bölümde tamamlandı. Her kullanıcının artık bir Louvain topluluğu ve bu topluluğun keşifsel bir fandom etiketi var (`community_membership.csv` ve `community_fandom_labels.csv` tabloları `community` sütunu üzerinden birleştirilebilir). Etiket kullanıcı başına değil **topluluk başına** verildi.
- **Fandom assortativity:** Ön bildirimin öngördüğü fandom etiketine göre eş seçimlilik bu bölümde hesaplandı (bkz. 3.5). Raporda ağ inşası bölümündeki **derece** assortativity ile karıştırılmamalı. İkisi farklı ölçülerdir ve ikisi de raporda yer alabilir.

---

## 5. Sınırlılıklar (raporda yazılmalı)

- **Etiketler keşifseldir ve elle verilmiştir.** Topluluğun yorumlarında baskın olan grubu ve konuyu özetler. Üyelerin gerçek fandom aidiyetini kanıtlamaz.
- Gpos parçalı olduğu için modülerlik yapay olarak yüksektir. En büyük bileşendeki değer (0,884-0,900) daha dürüst bir ölçüdür.
- Analiz 10 ve üzeri üyeli 41 toplulukla sınırlıdır. Gpos'taki kullanıcıların %54,5'i daha küçük topluluklarda kalıyor ve etiketlenmedi.
- TF-IDF dokümanları üyelerin **bütün** yorumlarını içerir. Bir kullanıcı farklı videolarda farklı konulara yorum yaptıysa, bu yorumlar da topluluk dokümanına karışır.
- `matched_keywords` ön işleme ekibinin anahtar kelime listesine bağlıdır. Listede olmayan grupları (örneğin LE SSERAFIM) yalnızca TF-IDF terimleri gösteriyor.
- Duygu etiketleri model çıktısıdır (BERTurk) ve bu bölümde yeniden doğrulanmadı.
- Louvain sonucu seed'e çok az bağlı olsa da topluluk numaraları seed ya da γ değişirse değişir. Etiketler γ = 1 ve seed 42 içindir.

---

## 6. Rapor ve sunum için hazır cümleler

- "Pozitif etkileşim ağında (Gpos) Louvain algoritması farklı resolution değerleriyle (γ = 0,25-3) ve beş farklı seed ile çalıştırılmıştır. Standart modülerlik γ = 1'de en yüksek değeri almış (tüm ağda 0,980, en büyük bileşende 0,900), bölümleme seed'den bağımsız çıkmıştır (NMI ≈ 0,99). Bu nedenle γ = 1 seçilmiştir."
- "Louvain 463 topluluk bulmuştur. Bunların çoğu 2-3 kullanıcılık kopuk parçalardır. 10 ve üzeri üyeli 41 topluluk, kullanıcıların %45,5'ini kapsamakta ve toplam modülerliğin %58'ini oluşturmaktadır."
- "Her topluluk için üyelerin yorumlarından sublinear TF-IDF (1-2 gram) matrisi oluşturulmuş, ayırt edici terimler, fandom anahtar kelimeleri ve örnek yorumlar birlikte incelenerek topluluklara keşifsel fandom etiketi verilmiştir."
- "Toplulukların 19'u tek bir fandomun iç dayanışmasını, 12'si iki fandomun karşılaştırmasını, 10'u ise K-pop dinleyicisinin toplumsal algısına dair genel tartışmaları yansıtmaktadır."
- "Topluluklar kalıcı fandomlardan çok tartışma merkezlidir: toplulukların yarısı yalnızca bir ya da iki videonun yorumlarından oluşmaktadır. Pozitif bağlar, aynı tartışmada aynı tarafı tutan kullanıcılar arasında kurulmaktadır."
- "Pozitif ağın topluluklarında bile üyelerin yorumlarının ortalama %39'u negatiftir. NewJeans-HYBE anlaşmazlığı etrafında oluşan toplulukta bu oran %72'ye çıkmaktadır. Kullanıcılar kendi taraflarıyla pozitif, karşı tarafla negatif etkileşime girmektedir."
- "Fandom assortativity katsayısı pozitif ağda 0,66, negatif ağda 0,71'dir. Kullanıcıların aynı videonun altında bulunmasından kaynaklanan benzerlik ayıklandığında bile katsayı beklenenden 0,17 yüksek kalmaktadır (p < 0,001). Kullanıcılar ağırlıklı olarak kendi grubunu konuşan kişilerle etkileşime girmektedir."
- "Negatif etkileşimlerin de büyük çoğunluğu aynı grup hakkında konuşan kullanıcılar arasında gerçekleşmektedir. Kutuplaşma, fandomlar arası bir çatışmadan çok aynı grup etrafında taraf tutma biçiminde ortaya çıkmaktadır. Gruplar arası en belirgin negatif eksenler BTS ile BLACKPINK ve BTS ile NewJeans arasındadır."
- "Pozitif ve negatif bağları birlikte kullanan işaretli topluluk tespiti (Traag ve Bruggeman, 2009) uygulandığında bulunan 26 kampın 25'i Louvain topluluklarıyla örtüşmüştür. Bu, fandom topluluklarının yöntemden bağımsız olarak sağlam olduğunu göstermektedir."
- "Negatif etkileşimin yalnızca %0,9'u iki kamp arasında gerçekleşmektedir. Negatif ağırlığın %72'si hiçbir destek grubuna ait olmayan kullanıcılardan gelmekte, kamplar ise negatif ağırlığın %6'sını yazıp %22'sini almaktadır. Kutuplaşma, örgütlü kampların çatışmasından çok bağlantısız bireylerin fandom gruplarına yönelik negatif tepkisi biçiminde ortaya çıkmaktadır."
- "Ağın en büyük bileşeni ağırlıklı olarak K-pop'un genel algısına dair tartışmalardan oluşurken, belirli fandom çatışmaları (NewJeans-HYBE, ship tartışmaları, TWICE ile BLACKPINK karşılaştırması) ağın geri kalanından kopuk ayrı bileşenlerde yer almaktadır."

**Sunum için önerilen sıra (topluluk bölümü, 5-6 slayt):**
1. Yöntem: neden Gpos, Louvain ve γ testi (`louvain_resolution_duyarlilik.png`)
2. Topluluk yapısı: 463 topluluk, 41 büyük topluluk, modülerlik katkıları (`louvain_modulerlik_katkisi.png`)
3. Fandom etiketleri: ısı haritası (`topluluk_fandom_isi_haritasi.png`) ve 3.3'teki örnek tablo
4. Fandom assortativity: 3.5'teki tablo ve karışım matrisi (`fandom_karisim_matrisi.png`)
5. İşaretli topluluk tespiti: karşılaştırma grafiği (`isaretli_bolumleme_karsilastirma.png`) ve "negatif ağırlık kimden kime" tablosu
6. Bulgular: tartışma merkezli topluluklar, pozitif ağda negatif dil, kopuk fandom adaları, aynı grup etrafında taraf tutma. Gephi görseli için `Gpos_louvain.gexf` dosyasını `fandom_label`'a göre renklendirin.

---

## 7. Sıradakiler için

- **Rapor yazacaklar:** Bölüm 3 (sonuçlar), 4 (ön bildirimle ilişki) ve 5 (sınırlılıklar) doğrudan kullanılabilir.
- **Sunum hazırlayacaklar:** Bölüm 6'daki slayt sırası ve rakamlar yeterli. Yorum alıntılamadan önce içinde kullanıcı adı olup olmadığını kontrol edin.
- **Etiketleri değiştirmek isteyen:** Etiketler artık `src/fandom_labels.py` dosyasında (not defteri ve `main.py` ikisi de buradan okuyor). Dosyayı düzenleyip `python main.py` ya da not defterini baştan çalıştırın.
