# Proje Denetim Raporu

**Proje:** Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi (BLM4150)
**Denetim tarihi:** 19 Aralık 2026, `main` dalı, commit `9812208`
**Sunum dosyası:** `sunum/Dijital_Kutuplasma_Sunumu.pptx` (22 slayt, her slaytta konuşmacı notu)

**Yöntem.** Kod, üç not defteri, tablolar, görseller ve devir notları okundu. `python main.py`, `requirements.txt` sürümleriyle ayrı bir klasöre baştan çalıştırıldı. Temel sayılar `data/sentiment_results.csv` dosyasından bağımsız olarak yeniden hesaplandı.

**İşaretleme.** **[Ek kontrol]** ile başlayan sayılar bu denetim sırasında hesaplandı. Proje çıktısı değildir ve üreten kod depoda yoktur.

---

## 1. Genel teknik değerlendirme

Ağ inşasından sonraki bölüm sağlamdır: kod çalışıyor, sonuçlar yeniden üretiliyor ve yöntem seçimleri gerekçeli. Veri toplama, ön işleme ve duygu çıkarımının kodu ise depoda yok. Bu üç aşamanın yalnızca birleşik çıktısı (`sentiment_results.csv`) var.

**Güçlü yönler**
- Boru hattı hatasız tamamlandı (bu bilgisayarda 73 saniye). 27 tablonun 25'i birebir aynı çıktı. Kalan ikisinde (`network_stats.csv`, `nodes.csv`) yalnızca Louvain'e bağlı satırlar farklı ve bu durum 6. üyenin devir notunda açıklanmış.
- Pozitif ve negatif etkileşim ayrı ağlarda tutulmuş.
- Küçük örneklemler Wilson alt sınırıyla, video etkisi video içi permütasyonla kontrol edilmiş.
- Louvain sonucu, işaretli topluluk tespitiyle ikinci kez sınanmış.

**Zayıf yönler, önem sırasıyla**
1. Duygu modelinin doğruluğu ölçülmemiş. W+, W−, topluluklar ve çatışma oranlarının tamamı bu etiketlere dayanıyor.
2. İlk üç aşama yeniden üretilemiyor.
3. YouTube'un düz yanıt listesi nedeniyle yanıtın gerçek hedefi çoğu zaman bilinmiyor.
4. Nihai rapor (`final_report.md`) yok.

---

## 2. Üye bazında durum

| Ekip üyesi | Sorumluluk | Tamamlanan işler | Eksik işler | Durum |
|---|---|---|---|---|
| 1. Üye | Veri toplama, YouTube API | Birleşik dosyada yanıt hiyerarşisi: 11.106 yanıtın tamamının ana yorumu mevcut, yinelenen yorum anahtarı yok | `data_collection.py`, `youtube_comments_raw.csv`, `data_collection_report.md`, veri sözlüğü | **Doğrulanamadı** |
| 2. Üye | Ön işleme, EDA | Birleşik dosyada `matched_keywords`, `yorum_kategorisi`, `is_reply` alanları | `preprocessing.py`, `comments_cleaned.csv`, `users_initial.csv`, `01_eda_overview.png` | **Doğrulanamadı** |
| 3. Üye | BERTurk duygu analizi | 13.387 yorumun hepsinde etiket, skor ve güven değeri | `sentiment_analysis.py`, `sentiment_error_audit.csv`, model adı ve eşik bilgisi | **Kısmen tamamlandı** |
| 4. Üye | Ağ inşası, merkezîlik | Üç ağ, topoloji, altı ölçüt, ayrıca HITS ve strength | Beklenen dosyalarda eksik yok | **Tamamlandı** |
| 5. Üye | Louvain, TF-IDF | γ testi, 463 topluluk, 41 etiket, fandom assortativity, işaretli analiz | Beklenen içerikte eksik yok | **Tamamlandı** |
| 6. Üye | Etkileşim, görselleştirme, entegrasyon | Yönlü oranlar, Wilson, ısı haritası, ağ görselleri, `main.py` | `final_report.md`; belgelenen dal ve PR akışı Git geçmişinde görünmüyor | **Kısmen tamamlandı** |

"Doğrulanamadı", işin yapılmadığı anlamına gelmez. Kod başka bir yerde (örneğin ekip Drive'ında) olabilir; not defteri çıktısında `SosyalAğ_Proje` adlı ayrı bir klasör görünüyor.

### Yedi denetim sorusu

| Soru | 1. Üye | 2. Üye | 3. Üye | 4. Üye | 5. Üye | 6. Üye |
|---|---|---|---|---|---|---|
| Çalışma yapılmış mı? | Yalnızca dolaylı kanıt | Yalnızca dolaylı kanıt | Etiketler var | Evet | Evet | Büyük ölçüde |
| Kod çalışıyor mu? | Kod yok | Kod yok | Kod yok | Evet | Evet | Evet |
| Beklenen çıktılar var mı? | Hayır | Hayır | Birleşik dosya var | Evet | Evet, farklı adla | Rapor dışında, farklı adla |
| Çıktı anlamlı mı? | Hiyerarşi tutarlı | Alanlar tutarlı | Belirli ifadelerde hata işareti | Evet | Evet | Evet |
| Entegre mi? | Çıktı üzerinden | Çıktı üzerinden | Çıktı üzerinden | `main.py` içinde | `main.py` içinde | Entegrasyonu kuran bölüm |
| Öncelikli iyileştirme | Kodu ve raporu eklemek | Kodu ve EDA'yı eklemek | Elle etiketli doğrulama | Yanıt hedefini iyileştirmek | İkinci kodlayıcı, kappa | Rapor, çerçeve hatası |

### Beklenen ve mevcut dosya adları

| Beklenen | Depodaki karşılığı |
|---|---|
| `comments_with_sentiment.csv` | `data/sentiment_results.csv` (Git dışında tutuluyor) |
| `community_detection.py`, `fandom_analysis.py` | `src/community_analysis.py`, `src/fandom_labels.py` |
| `user_communities.csv` | `community_membership.csv` |
| `community_summary.csv` | `community_fandom_labels.csv` |
| `community_keywords.csv` | `community_tfidf_top_terms.csv`, `community_fandom_keywords.csv` |
| `interaction_analysis.py` | `src/intercommunity.py` |
| `visualization.py` | Ayrı modül yok; çizimler `intercommunity.py` ve not defterlerinde |
| `community_interactions.csv` | `intercommunity_louvain_rates.csv`, `intercommunity_fandom_rates.csv` |
| `02_heatmaps.png`, `03_networks.png` | `outputs/figures/` altında ayrı PNG dosyaları |

---

## 3. Eksiklikler ve hatalar

### Yöntemle ilgili

1. **Duygu modeli onay ifadelerini negatif okuyabiliyor.** [Ek kontrol] "haklısın/haklisin" geçen ve 40 karakterden kısa 77 yorumun 44'ü negatif, 30'u nötr, yalnızca 3'ü pozitif etiketli. Negatiflerin ortalama güveni 0,75. Bu, modelin genel doğruluk oranı değildir, ama destek yanıtlarının G_neg'e kaydığını düşündürür.
2. **Self-loop sayılan yanıtların çoğu muhtemelen başkasına yazılmış.** [Ek kontrol] 1.920 yanıtın 1.643'ü (%86), aynı başlıkta başka biri yazdıktan sonra gelmiş. Düşük karşılıklılık ve yıldız yapısı bu nedenle kısmen veri biçiminin ürünüdür.
3. **Örneklem seçilmiş.** [Ek kontrol] 2.281 ana yorumun tamamının en az bir yanıtı var; yanıtsız ana yorumlar dosyada yok. Tek video yorumların %34'ünü oluşturuyor.
4. **BLACKPINK → BTS "ittifak" bulgusu sınırda.** [Ek kontrol] Kullanıcı bazında kümeli bootstrap ile alt sınır %22,5 (yazana göre) ve %21,7 (alana göre); eşik %22,4. NewJeans ve BTS çatışması aynı kontrolden iki yönde de geçiyor.
5. **%72 "yalnız kullanıcı" bulgusu kısmen tanım gereği.** Yalnızca negatif yanıt yazan biri pozitif bağla bir kampa giremez.
6. **Çoklu test düzeltmesi yok** (84 Louvain çifti, 54 fandom çifti).
7. **Derece dağılımı, çap ve ortalama yol uzunluğu hesaplanmamış.** Ağa "ölçeksiz" ya da "küçük dünya" denemez. Ayrıntı için `Ders_Uyumluluk_Analizi.md` dosyasına bakılabilir.

### Devir notlarında düzeltilmesi gereken ifadeler

| Belge | Yazan | Doğrusu |
|---|---|---|
| Ağ devir notu | "Hedef ana yorum sahibidir", her zaman | 277 yanıtta (%2,5) hedef başka bir kullanıcı |
| Ağ devir notu | En büyük bileşen %55,6 | %55,5 (3.103 / 5.586 = 0,5555) |
| Louvain devir notu | Güven dağılımı 26 / 13 / 2 | Tabloda 25 yüksek, 14 orta, 2 düşük |
| Louvain devir notu | "Toplulukların yarısı 1-2 videoda" | 41 topluluğun 26'sı (%63) |
| README | `uye3-ag`, `uye4-merkeziyet` | Görev planında 3. üye duygu, 4. üye ağ ve merkezîlik |

Ağ devir notundaki "henüz doğrulanmamış" varsayım sınandı: [Ek kontrol] en çok yanıt alan kullanıcı 192 yanıtı 96 farklı kişiden almış, en çok yazanın payı %8.

### Kod ve depo

- **Isı haritasındaki "kalın çerçeve" görünmüyor.** `alliance_conflict_heatmaps` çerçeveleri çiziyor, ancak kaydedilen görselde eşiği geçen hücreler ayırt edilemiyor. Olası neden, beyaz ızgara çizgilerinin üstte kalması; çerçeveye yüksek `zorder` vermek denenebilir.
- **Gizlilik.** `src/community_analysis.py` içindeki `PRIVATE_TERMS` listesi yorumlarda geçen kişi adlarını açıkça içeriyor. `community_sample_comments.csv` gerçek yorum metinleri içeriyor ve Git'te. `sentiment_results.csv` içindeki yorum anahtarları gerçek YouTube yorum kimliklerine benziyor; bu durumda veri anonim değil, takma adlıdır. Depo private kalmalı.
- `Gdir_en_agir_kenarlar.png` ve `Gneg_en_agir_kenarlar.png` görsellerinde düğümler üst üste biniyor. Sunumda kullanılmadı.
- Git geçmişinde iki commit var. Üye katkıları geçmişten ayırt edilemiyor.

---

## 4. Gerçek sayısal sonuçlar

| Konu | Sonuç | Kaynak |
|---|---|---|
| Toplam yorum / video | 13.387 / 56 | `sentiment_results.csv` |
| Yorum yazan kullanıcı | 5.677 (yanıt hedefleriyle 5.678) | aynı |
| Ana yorum / yanıt | 2.281 / 11.106 | aynı |
| Tarih aralığı | 11.10.2017 - 30.11.2026 | aynı |
| Duygu, tümü | 7.115 negatif (%53,1), 3.152 pozitif (%23,5), 3.120 nötr (%23,3) | aynı |
| Duygu, kullanıcılar arası 9.186 yanıt | %55,2 negatif, %22,4 pozitif, %22,4 nötr | `network_stats.csv` |
| Düğüm (G_dir / G_pos / G_neg) | 5.586 / 2.071 / 3.639 | aynı |
| Kenar | 6.048 / 1.670 / 3.603 | aynı |
| Yoğunluk | 0,00019 / 0,00039 / 0,00027 | aynı |
| Karşılıklılık | %3,4 / %1,7 / %3,9 | aynı |
| Louvain (G_pos, γ = 1) | 463 topluluk, Q = 0,980; en büyük bileşende 0,900 | `louvain_resolution_sweep.csv` |
| Analiz edilen topluluk | 41 topluluk, 942 kullanıcı (%45,5) | `community_fandom_labels.csv` |
| Fandom assortativity r | 0,689 / 0,663 / 0,710 | `fandom_assortativity.csv` |
| NewJeans → BTS | n = 44, %84 negatif, Wilson alt sınırı %71 | `intercommunity_fandom_rates.csv` |
| BTS → NewJeans | n = 68, %78 negatif, Wilson alt sınırı %67 | aynı |
| BLACKPINK → TWICE | n = 41, %44 pozitif, Wilson alt sınırı %30 | aynı |
| İşaretli analiz | 26 kamp, 515 kullanıcı; kamplar arası negatif ağırlık %0,9 | `signed_*.csv` |

**Depoda bulunmayan, bu yüzden raporlanmayan sonuçlar**
- Temizleme öncesi kayıt sayısı, bozuk ve eksik kayıt oranı
- API kota kullanımı
- Duygu modelinin doğruluk, F1 veya karışıklık matrisi
- Kullanılan BERTurk modelinin tam adı, eşik değerleri ve çıkarım ayarları

Mevcut dosyada `matched_keywords` yorumların %54'ünde boş. Bu eksik veri değildir; o yorumlarda listedeki bir anahtar kelime geçmiyor.

---

## 5. Sunumda kullanılan görseller

| Slayt | Görsel | Not |
|---|---|---|
| 9 | `Gdir_tum_ag.png` | Kırpıldı |
| 11 | `louvain_resolution_duyarlilik.png` | Olduğu gibi |
| 13 | `fandom_karisim_matrisi.png` | Olduğu gibi |
| 14 | `toplulukarasi_wilson_etkisi.png` | Yalnızca sağ panel |
| 15 | Fandom ittifak/çatışma ağı | Projenin `meta_network` fonksiyonuyla, aynı veriden daha büyük yazıyla yeniden çizildi |
| 16 | `fandom_ittifak_catisma_isi_haritasi.png` | Üst başlık kırpıldı |
| 17 | `isaretli_bolumleme_karsilastirma.png` | Olduğu gibi |

Diğer grafikler PowerPoint içinde düzenlenebilir grafiklerdir ve sayıları proje verisinden alınmıştır. 5. slayttaki EDA grafikleri depoda olmadığı için bu sunum için hesaplandı.

---

## 6. Sunumdan önce yapılacaklar

1. Kapak ve 20. slayttaki üye adlarını yazın.
2. 1, 2 ve 3. üyeler kodlarını depoya eklesin. Eklenirse 3, 18, 19, 20 ve 21. slaytları güncelleyin.
3. 3. üye, kullanılan modelin tam adını ve eşikleri netleştirsin.
4. Zaman kalırsa yaklaşık 400 yorumu iki kişi etiketlesin ve F1 hesaplansın. Jürinin en güçlü itirazını bu kapatır.
5. 2. slayttaki araştırma soruları projenin analizlerinden derlendi. Ön bildirimdeki ifadelerle karşılaştırın.

---

## 7. Muhtemel akademik sorular ve yanıtlar

**1. Duygu modelinizin doğruluğu nedir?**
Ölçülmedi. Etiketli bir test kümemiz yok. Kısa "haklısın" yorumlarında yaptığımız kontrol, modelin onay ifadelerini negatif okuyabildiğini gösterdi. Bu nedenle negatif oranları temkinle yorumluyoruz ve ilk sıradaki gelecek çalışmamız elle doğrulamadır.

**2. Modülerlik 0,98 çok yüksek değil mi?**
Yüksek, ama büyük kısmı ağın parçalı olmasından geliyor. G_pos 449 kopuk bileşenden oluşuyor ve her parça doğal olarak ayrı topluluk sayılıyor. En büyük bileşendeki değer 0,900'dür. Seyrek ağlarda rastgele grafikler de yüksek modülerlik verebilir; rastgele ağ karşılaştırması projede henüz yok.

**3. Louvain'i neden yalnızca pozitif ağda çalıştırdınız?**
Louvain her bağı yakınlık olarak yorumlar. Tüm yanıtlarda çalıştırıldığında negatif ağırlığın %96'sı topluluk içinde kalıyor, yani tartışan kişiler aynı gruba düşüyor. Negatif bağları da kullanan işaretli analiz ayrıca yapıldı ve 26 kampın 25'i Louvain topluluklarıyla örtüştü.

**4. Neden Wilson aralığı?**
Çiftlerin yarısında en fazla iki yanıt var. Tek yanıt negatifse ham oran %100'dür, Wilson alt sınırı ise %21'dir. Normal yaklaşım küçük örneklemde ve uç oranlarda güvenilir değildir.

**5. Yanıtlar bağımsız değil. Wilson geçerli mi?**
Haklı bir eleştiri; aynı kişi birden çok yanıt yazabiliyor. Bu yüzden kullanıcıları yeniden örnekleyen kümeli bootstrap uyguladık. NewJeans ve BTS çatışması iki yönde de korundu, BLACKPINK → BTS ittifakı sınırda kaldı.

**6. Fandom etiketi gerçek fan aidiyetini gösterir mi?**
Hayır. Kullanıcının en çok andığı grubu gösterir. Bir grubu eleştiren kişi de o grubu anar. Bu nedenle "X fanları" yerine "X'i konuşanlar" diyoruz.

**7. Negatif yanıtlar neden aynı grubun içinde çıkıyor?**
İki olası neden var: aynı grubun hayranı ile eleştirmeni tartışıyor ve videolar tek gruba odaklanıyor. Etiketler yalnızca aynı video içinde karıştırıldığında beklenen r 0,54, gözlenen 0,71. Video etkisi büyük, ama farkın tamamını açıklamıyor.

**8. Kullanıcılar birbirine yanıt vermiyor mu? Karşılıklılık neden %3,4?**
Bu değer kısmen veri biçiminden kaynaklanıyor. YouTube yanıtları ana yorumun altında düz listeliyor ve hedef çoğunlukla ana yorum sahibi görünüyor. Gerçek karşılıklılık muhtemelen daha yüksektir.

**9. En merkezî kullanıcı en etkili kullanıcı mı?**
Hayır. PageRank birincisi hiç yanıt yazmamış, yalnızca çok yanıt almış ve bunların %72'si negatif etiketli. Merkezîlik burada etkiyi değil, tepkinin yoğunlaştığı yeri gösteriyor.

**10. Betweenness neden çoğu kullanıcıda sıfır?**
Kullanıcıların çoğu ya yalnızca yanıt yazıyor ya da yalnızca yanıt alıyor. Yönlü bir yolun ortasında yer almak için ikisini de yapmak gerekir. G_dir düğümlerinin %94'ünde değer sıfırdır.

**11. Ağ ölçeksiz mi, küçük dünya mı?**
Bu iddiada bulunmuyoruz. Derece dağılımına güç kanunu uydurmadık, ortalama yol uzunluğunu hesaplamadık ve rastgele ağ karşılaştırması yapmadık.

**12. Topluluk etiketlerini kim, nasıl verdi?**
TF-IDF terimleri, fandom anahtar kelimeleri ve örnek yorumlar birlikte okunarak elle verildi. 25 etiket yüksek, 14'ü orta, 2'si düşük güvenli. Kodlayıcılar arası uyum raporlanmadı.

**13. Sonuçlar genellenebilir mi?**
Hayır. Veri 56 videoyla sınırlı, tek video yorumların %34'ünü oluşturuyor ve yalnızca yanıt almış ana yorumlar var. Sonuçlar bu örnekleme özgüdür.

**14. Çalışma baştan sona yeniden üretilebilir mi?**
Duygu etiketli dosyadan sonrası tek komutla üretiliyor; 27 tablonun 25'i birebir aynı çıktı. Veri toplama, ön işleme ve duygu çıkarımının kodu şu anda depoda değil.

**15. Kişisel verileri nasıl korudunuz?**
Kullanıcı kimlikleri takma adlara çevrildi ve ham veri depoya eklenmedi. Yorum metinleri aranabilir olduğu için veri tam anonim değildir; bu yüzden depo private tutulmalı ve sunumda kullanıcı adı bulunmamalıdır.
