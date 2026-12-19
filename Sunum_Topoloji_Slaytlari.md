# Sunum: Ağ Topolojisi ve Gerçek Dünya Ağı (10 slayt, içerik ve konuşmacı notları)

> **Not:** Proje klasöründe mevcut bir sunum dosyası (.pptx) bulunamadı. Bu dosya güncellenecek sunumun slayt içeriğini ve konuşmacı notlarını verir.
> - Görseller `outputs/figures/` klasöründedir.
> - Rakamların hepsi `python main.py` çıktılarındandır (`outputs/tables/topology_*.csv`).
> - Gerçek kullanıcı adı veya kanal kimliği kullanılmamalıdır.

---

## Slayt 1: Veri kaynağı

- 56 YouTube videosu, 13 387 yorum, 5 677 anonim kullanıcı (`u_…`), 2017–2026
- Ana yorumlar K-pop anahtar kelimesiyle seçildi; ağ bu yorumların altındaki **yanıt dizilerinden** oluşuyor
- Kimliklerin %93.7'si YouTube biçiminde. 844 yanıt yerel anahtarlı; bunlar sonuçları değiştirmiyor (duyarlılık testi).
- Satırların %34'ü tek videodan, %54'ü ilk 5 videodan geliyor

**Konuşmacı notu:**
- Veri YouTube biçimiyle uyumlu, ama toplama betiği projede yok; "API ile toplandı" diyemiyoruz, "YouTube yorum verisi" diyoruz.
- Seçim yanlılığı var: yalnızca K-pop'tan söz eden ana yorumlar ve altındaki yanıtlar alındı.
- Yerel anahtarlı 844 kaydı çıkarınca en büyük bileşen ve bütün topoloji ölçüleri aynı kaldı.

---

## Slayt 2: Ağ yapısı: yönlü, işaretli, ağırlıklı

- **Gdir:** tüm yanıtlar, yanıt veren → yanıt alan (5 586 düğüm, 6 048 kenar)
- **Gpos / Gneg:** pozitif / negatif yanıtlar (1 670 / 3 603 kenar)
- **Ağırlık:** \|duygu skoru\| toplamı; yanıt sayısı ayrı bir öznitelik
- **Topoloji ölçüleri:** yol, kümelenme ve k-core **yönsüz izdüşümde**; ağırlık kullanılmadı

**Konuşmacı notu:**
- Yönlü ağda en büyük güçlü bileşen yalnızca 71 kişi; sıralı çiftlerin %0.13'ü arasında yönlü yol var. Bu yüzden yol ve kümelenme yönsüz izdüşümde hesaplandı.
- Ağırlık bir yoğunluk, uzaklık değil; yol uzunluğuna katılmadı.
- Gneg'in ağırlığı da \|skor\| olduğu için negatif ağırlık sorunu yok.

---

## Slayt 3: Derece dağılımı

Görsel: `topoloji_derece_dagilimi.png`

- Ağır kuyruk: Gdir'de bir kullanıcı 103 farklı kişiden yanıt almış (ortalama 1.08)
- Kullanıcıların %62'si hiç yanıt almamış; giriş derecelerinin %28'i ilk %1'e gidiyor
- κ = ⟨k²⟩/⟨k⟩²: giriş derecesinde 13.6 (Poisson'da 1.9)

**Konuşmacı notu:**
- Hub'lar çok yanıt alan ana yorum sahipleri.
- Çıkış derecesi daha dengeli: çoğu kişi bir iki kez yanıt yazıyor.

---

## Slayt 4: Güç kanunu testi

Görsel: `topoloji_guc_kanunu.png`

- Clauset vd. (2009): xmin + α en çok olabilirlikle, 200 örnekli bootstrap, alternatif dağılımlarla olabilirlik oranı testi
- Üstel dağılım her dizide reddedildi: **ağır kuyruk var**
- Toplam derecede **log-normal ve kesik güç kanunu daha iyi** (Gdir p = 0.003, Gneg p = 0.018); Gpos'ta ayırt edilemiyor
- **Sonuç: ağ "scale-free" değil**

**Konuşmacı notu:**
- Log-log grafikte düz bir çizgi görmek yeterli değil; istatistiksel test şart.
- Kuyruk yalnızca 1–2 onluk aralıkta; bu kadar kısa bir kuyrukta güç kanunu ile log-normali ayırmak zor.
- Testlerin hiçbirinde güç kanunu en iyi model çıkmadı.

---

## Slayt 5: Küçük dünya

Görsel: `topoloji_kucuk_dunya.png`

- En büyük bileşen (Gdir): L = 9.35, çap 28, transitivity 0.007, yalnızca 94 üçgen
- ER: L = 11.87 · derece korunan rastgele ağ: L = 5.56
- Yollar ER'den kısa, ama derece korunan rastgele ağdan %68 uzun
- **Sonuç: küçük dünya değil**

**Konuşmacı notu:**
- Küçük dünya için hem kısa yol hem yüksek kümelenme gerekir; bizde kümelenme neredeyse yok (düğümlerin %96'sının yerel kümelenmesi 0).
- ER'ye göre σ ≈ 31 çıkıyor, ama bu seyrek ağlarda C_r ≈ 0 olmasından kaynaklanan bir yapaylık. Derece korunan modelde σ = 0.75.
- Watts–Strogatz uygulanamadı: ⟨k⟩ ≈ 2 olduğundan k = 2 halka kafesinde kümelenme sıfır.

---

## Slayt 6: k-core

Görsel: `topoloji_kcore.png`

- Gdir kabukları: 4454 / 942 / 156 / 34 (k = 1…4)
- En iç çekirdek: 34 kullanıcı; derece korunan rastgele ağ da k = 4 veriyor
- Çekirdek kullanıcılar çok daha merkezî (medyan 10.5 komşu, çevrede 1)
- Çekirdek 2 Louvain topluluğunda ve büyük ölçüde iki videoda

**Konuşmacı notu:**
- k-core ağaç benzeri ağda sınırlı bilgi veriyor.
- En iç çekirdek derece dağılımıyla açıklanıyor; ayrı bir "çekirdek grup" kanıtı değil.
- 2-core rastgeleden %28–46 büyük: biraz daha fazla karşılıklı tartışma var.

---

## Slayt 7: Gerçek dünya ağı özellikleri

| Var | Yok |
|---|---|
| Seyreklik (yoğunluk ~10⁻⁴) | Yüksek kümelenme |
| Ağır kuyruklu, heterojen derece | Küçük dünya |
| Hub'lar (ana yorum sahipleri) | Dev bileşen (en büyüğü %56; Gpos'ta %19) |
| Rastgeleden yüksek karşılıklılık (0.034'e karşı 0.0001) | Ölçekten bağımsızlık (scale-free) |
| Güçlü disassortativity (r = −0.25) | |

**Konuşmacı notu:**
- Gerçek dünya verisi kullanmak, ağın bütün gerçek dünya ağı özelliklerini taşıdığı anlamına gelmez.
- Bu ağ kalıcı ilişkilerin değil, video altındaki konuşma anlarının ağıdır.

---

## Slayt 8: Rastgele ağlarla karşılaştırma

Görsel: `topoloji_gercek_vs_rastgele.png`

- Aynı n ve m, bağlı; her model 20 örnek, tohum 42
- ER (rastgele ağaç + rastgele kenar) ve konfigürasyon (derece korunan, bağlı yeniden kablolama)
- Derece korunan rastgele ağa göre gerçek ağda:
  - daha uzun yollar ve çap,
  - daha disassortatif yapı,
  - çok daha yüksek karşılıklılık.
- Modülerlik: gerçek 0.884, rastgele 0.82: **fark küçük**

**Konuşmacı notu:**
- Rastgele ağaç benzeri ağlar da yüksek modülerlik veriyor; yüksek Q tek başına güçlü topluluk kanıtı değil.

---

## Slayt 9: Topluluklar = video yorum dizileri

- Topluluk içi yanıtların medyan %98'i tek bir videodan geliyor; toplulukların %45'i tamamen tek videoda
- Fandom assortativity r = 0.69, ama video korunan rastgele ağda bile 0.50
- Topluluklar kalıcı fandom grupları değil, büyük ölçüde video tartışmaları

**Konuşmacı notu:**
- Fandom etiketi "hangi fandomun konuşulduğu bir dizi" anlamına gelir; üyelerin kalıcı bir grup oluşturduğunu göstermez.

---

## Slayt 10: Değerlendirme ve sınırlılıklar

- **Ağın tanımı:** seyrek, hub'lı, ağaç benzeri, video adalarına bölünmüş, negatif ağırlıklı bir etkileşim ağı
- **Scale-free değil**, küçük dünya değil; ağır kuyruk ve heterojenlik var
- **Sınırlılıklar:**
  - anahtar kelimeyle seçim,
  - toplama yöntemi belgelenmemiş,
  - duygu etiketleri model çıktısı,
  - yönlü yollar neredeyse yok,
  - 20 rastgele örnek.
- Kod: `src/advanced_network_analysis.py` · `python main.py --steps topoloji` · `pytest tests`

**Konuşmacı notu:**
- Kutuplaşma sonuçlarımız (negatif baskınlık, topluluklar arası çatışma) bu sınırlılıklarla birlikte okunmalı.
- Özellikle topluluk bulgularında video etkisi göz önünde tutulmalı.
