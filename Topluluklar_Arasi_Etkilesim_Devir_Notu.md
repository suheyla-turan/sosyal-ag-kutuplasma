# Topluluklar Arası Etkileşim, Görselleştirme ve Entegrasyon: Devir Notu

**Proje:** Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi (BLM4150)
**Bu bölümün sorumlusu:** 6. üye, topluluklar arası etkileşim, görselleştirme ve entegrasyon
**Girdi:** `data/sentiment_results.csv` ve 5. üyenin çıktıları (`community_membership.csv`, `community_fandom_labels.csv`)
**Bu belge kimin için:** Raporu ve sunumu hazırlayacak arkadaşlar ve depoya kod ekleyecek üyeler.

---

## 1. Dosyalar

| Yol | İçerik |
|---|---|
| `Topluluklar_Arasi_Etkilesim_ve_Entegrasyon.ipynb` | Çalıştırılmış not defteri |
| `src/intercommunity.py` | Oranlar, Wilson aralığı, sınıflandırma, ısı haritası ve ağ görselleri |
| `main.py` | Uçtan uca boru hattı |
| `src/graph_export.py` | Düğüm tablosu ve GEXF (ağ inşası not defterinden taşındı) |
| `src/fandom_labels.py` | 5. üyenin fandom etiketleri (not defterinden taşındı) |
| `README.md`, `requirements.txt`, `.gitignore` | Depo düzeni, kurulum, Git kuralları |
| `outputs/tables/intercommunity_baseline.csv` | Genel pozitif / negatif oran |
| `outputs/tables/intercommunity_louvain_rates.csv` | Louvain toplulukları arası yönlü oranlar ve Wilson sınırları |
| `outputs/tables/intercommunity_fandom_rates.csv` | Fandom grupları arası yönlü oranlar ve Wilson sınırları |
| `outputs/tables/intercommunity_fandom_asymmetry.csv` | A → B ve B → A yan yana |
| `outputs/figures/fandom_ittifak_catisma_isi_haritasi.png` | İttifak ve çatışma ısı haritaları |
| `outputs/figures/fandom_ittifak_catisma_ag.png` | Fandom grupları arası yönlü ağ |
| `outputs/figures/toplulukarasi_ag.png` | Louvain toplulukları arası yönlü ağ |
| `outputs/figures/toplulukarasi_wilson_etkisi.png` | Ham oran ile Wilson alt sınırının karşılaştırması |
| `outputs/graphs/topluluklar_arasi.gexf` | Topluluk düzeyi ağ (Gephi): 41 düğüm (≥10 üyeli topluluklar), 84 yönlü kenar. 7 topluluk (13, 23, 27, 32, 34, 35, 39) diğer büyük topluluklara hiç yanıt yazmadığı/almadığı için izole görünür; bu gerçek bir durumdur. |

---

## 2. Ne yapıldı ve neden

**Yönlü oranlar.** A → B, A'daki kullanıcıların B'deki kullanıcılara yazdığı yanıtlar. Her yönlü çift için pozitif, negatif ve nötr yanıt sayısı ile oranlar hesaplandı. İki yön ayrı hesaplandı, çünkü ilişki asimetrik olabilir.

**Karşılaştırma noktası.** Kullanıcılar arası yanıtların %55,2'si negatif, %22,4'ü pozitif. Bir çiftin "çatışma" sayılması için genel orandan belirgin biçimde yüksek olması gerekir. %60 negatif bir çift bu veride ortalamaya yakın bir çifttir.

**Küçük örneklem kontrolü (Wilson).** Tek bir negatif yanıt %100 negatif oran verir ama neredeyse hiçbir bilgi taşımaz. Wilson güven aralığının alt sınırı "gerçek oran en az bu kadar" der ve az veride kendiliğinden düşük kalır. Sınıflandırma:
- **Çatışma:** negatif oranın Wilson alt sınırı > %55,2
- **İttifak:** pozitif oranın Wilson alt sınırı > %22,4
- **Belirsiz:** ikisi de değil

Bütün yanıtlar negatifken bile "çatışma" denebilmesi için **en az 5 yanıt** gerekiyor.

**İki düzey.**
1. **Louvain toplulukları (41 topluluk):** Görev zincirinin devamı. Dikkat: bu topluluklar pozitif bağlardan kurulduğu için topluluk içi yanıtlar tanım gereği pozitife, topluluklar arası yanıtlar negatife kayar. Bu düzeyde mutlak oranlar değil, çiftler arasındaki farklar yorumlanmalı.
2. **Fandom grupları (8 grup + DİĞER):** Her kullanıcının grubu kendi yorumlarında en çok andığı grup. Duygudan bağımsız olduğu için asıl ittifak/çatışma yorumu bu düzeyden yapılmalı.

---

## 3. Sonuçlar

### 3.1 Fandom grupları arası (asıl bulgular)

İki ucu etiketli 3.392 yanıt var: grup içi 2.575, gruplar arası 817.

| Yön | n | Pozitif | Negatif | İlişki |
|---|---|---|---|---|
| NewJeans → BTS | 44 | %7 | %84 | **çatışma** |
| BTS → NewJeans | 68 | %13 | %78 | **çatışma** |
| NewJeans → NewJeans | 291 | %13 | %75 | **çatışma** |
| BLACKPINK → BTS | 168 | %30 | %42 | **ittifak** |
| BTS → BLACKPINK | 137 | %27 | %45 | belirsiz |
| BLACKPINK → TWICE | 41 | %44 | %17 | **ittifak** |
| TWICE → BLACKPINK | 48 | %33 | %46 | belirsiz |
| BTS → Stray Kids | 70 | %34 | %49 | **ittifak** |
| Stray Kids → BTS | 38 | %18 | %61 | belirsiz |
| Stray Kids → Stray Kids | 285 | %33 | %40 | **ittifak** |

1. **En net çatışma ekseni NewJeans ↔ BTS, iki yönde de.** İki grup da HYBE'a bağlı ve bu eksen HYBE-ADOR anlaşmazlığıyla örtüşüyor.
2. **NewJeans kendi içinde de çatışmalı.** Anlaşmazlığın iki tarafı da NewJeans'i konuşuyor.
3. **İlişkiler asimetrik.** BLACKPINK'i konuşanlar BTS'e ve TWICE'a görece olumlu yanıt veriyor, ters yönde bu görülmüyor. Stray Kids'i konuşanlar BTS'e %61 negatif yanıt veriyor, BTS'i konuşanlar ise Stray Kids'e ittifak düzeyinde olumlu.
4. **Stray Kids, büyük gruplar arasında kendi içinde en olumlu grup.**

### 3.2 Louvain toplulukları arası

- Topluluklar arası yalnızca 245 yanıt var ve bunlar 84 yönlü çifte dağılıyor. Çiftlerin yarısında en fazla 2 yanıt var.
- Wilson kontrolü olmasaydı tek negatif yanıtla %100 "çatışma" görünen onlarca çift olacaktı. Wilson sonrası **yalnızca 4 çift çatışma** olarak kalıyor.
- En güçlü çatışma, 5. üyenin ikisini de "NewJeans / HYBE" diye etiketlediği **topluluk 9 ile topluluk 17** arasında: 9 → 17 yönünde 29 yanıtın 27'si, 17 → 9 yönünde 8 yanıtın 8'i negatif. Aralarındaki yanıtlar okunduğunda topluluk 9 ağırlıklı olarak NewJeans'i, topluluk 17 ağırlıklı olarak HYBE/sözleşme tarafını savunuyor (iki tarafta da istisnalar var). Yani bu iki topluluk **aynı anlaşmazlığın iki karşıt tarafı**.

---

## 4. Entegrasyon

`python main.py` bütün tabloları ve GEXF dosyalarını yaklaşık 45 saniyede baştan üretir. Aşamalar: `ag`, `merkeziyet`, `disa_aktarim`, `topluluk`, `toplulukarasi`. Ayrıntılar `README.md` dosyasında.

**Yapılan düzenlemeler:**
- Ağ inşası not defterindeki düğüm tablosu ve GEXF kodu `src/graph_export.py` modülüne taşındı (davranış aynı).
- 5. üyenin etiketleri `src/fandom_labels.py` dosyasına taşındı. Not defteri ve `main.py` aynı dosyayı okuyor.
- **Tekrarlanabilirlik düzeltmesi:** Python her çalıştırmada metin hash sırasını değiştiriyor ve networkx'in bazı adımları buna bağlı. Bu yüzden Louvain sonuçları küçük ölçüde oynuyordu. `main.py` kendini `PYTHONHASHSEED=0` ile başlatıyor. 5. üyenin en büyük bileşen fonksiyonu da sabit sıralı hale getirildi. Bu düzeltme 5. üyenin en büyük bileşen γ tablosunda üçüncü basamakta küçük değişikliklere yol açtı. Devir notu güncellendi, ana sonuçlar (Q = 0,980, 41 topluluk, etiketler) değişmedi.

**Entegrasyon testi:** Boru hattı boş klasöre baştan çalıştırıldı ve 27 tablo karşılaştırıldı. 25'i birebir aynı. Farklı olan ikisi önceki aşamaların **Colab'da** üretilmiş tabloları:
- `network_stats.csv`: yalnızca Louvain'e bağlı dört satır farklı. Örneğin Gdir topluluk sayısı Colab'da 537, yerelde ±2 farklı; modülerlik üçüncü basamakta farklı.
- `nodes.csv`: yalnızca `louvain_gdir` numaraları farklı (bölümleme benzerliği NMI = 0,978).

**Öneri:** Raporun son sürümünden önce bütün çıktılar `python main.py` ile tek ortamda yeniden üretilsin. Ağ inşası devir notundaki Louvain sayıları (537 / 463 / 508 topluluk) o zaman kontrol edilmeli.

---

## 5. Git ve sürüm birleştirme

Kurallar `README.md` dosyasında. Özet:
- `main` her zaman çalışan sürüm. Her üye kendi dalında çalışır (`uye5-topluluk`, `uye6-entegrasyon` gibi).
- Birleştirme sırası veri akışını izler: veri → duygu → ağ → merkeziyet → topluluk → topluluklar arası.
- Pull request öncesi `python main.py --out outputs_kontrol` hatasız çalışmalı, değişen rakamlar PR'da yazılmalı.
- Not defterlerini yalnızca sahibi değiştirir. Ortak kod `src/` altında tutulur.
- `data/` ve zip dosyaları depoya girmez. Depo **private** olmalı.
- Rapora giren sürüm `main` üzerinde etiketlenir (`v1.0-rapor`).

---

## 6. Sınırlılıklar (raporda yazılmalı)

- Louvain düzeyindeki mutlak oranlar yöntem gereği yanlı (bkz. 2).
- Fandom etiketi "en çok konuşulan grup"tur, kesin fan aidiyeti değildir.
- Wilson aralığı yalnızca örneklem belirsizliğini hesaba katar, duygu modelinin etiket hatalarını değil.
- Yanıtlar bağımsız değil. Aynı kişinin aynı kişiye yazdığı çok sayıda yanıt n'yi şişirebilir, gerçek belirsizlik Wilson aralığından biraz geniştir.

---

## 7. Rapor ve sunum için hazır cümleler

- "Topluluklar arası yönlü etkileşim oranları hesaplanmış, küçük örneklemli çiftlerin yanıltıcı olmasını önlemek için sınıflandırma ham oranlar yerine %95 Wilson güven aralığının alt sınırına göre yapılmıştır. Bir çift, alt sınır genel negatif oranı (%55,2) aştığında çatışma, genel pozitif oranı (%22,4) aştığında ittifak olarak sınıflandırılmıştır."
- "Louvain toplulukları arasındaki 84 yönlü çiftin yarısında en fazla iki yanıt bulunmaktadır. Wilson kontrolü uygulandığında yalnızca dört çift çatışma olarak kalmıştır."
- "Fandom grupları düzeyinde en belirgin çatışma ekseni NewJeans ile BTS arasındadır. İki yönde de yanıtların dörtte üçünden fazlası negatiftir. Bu eksen, iki grubun bağlı olduğu HYBE ile ADOR arasındaki anlaşmazlıkla örtüşmektedir."
- "Gruplar arası ilişkiler asimetriktir. BLACKPINK hakkında konuşan kullanıcılar BTS ve TWICE hakkında konuşanlara görece olumlu yanıt verirken ters yönde bu eğilim görülmemektedir."
- "NewJeans/HYBE olarak etiketlenen iki Louvain topluluğu arasındaki yanıtların neredeyse tamamı negatiftir. Bu iki topluluk aynı anlaşmazlığın karşıt taraflarını temsil etmektedir."

**Sunum için önerilen sıra (2-3 slayt):**
1. Yöntem: yönlü oranlar ve neden Wilson (`toplulukarasi_wilson_etkisi.png`: ham sıralama ile Wilson sıralaması yan yana)
2. İttifak / çatışma ısı haritası (`fandom_ittifak_catisma_isi_haritasi.png`) ve ağ (`fandom_ittifak_catisma_ag.png`)
3. Louvain düzeyi: NewJeans/HYBE'ın iki tarafı (`toplulukarasi_ag.png`)
