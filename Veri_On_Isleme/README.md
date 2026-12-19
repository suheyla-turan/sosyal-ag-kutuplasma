# K-pop topluluklarında sosyal ağ analizi — veri ön işleme

## Çalıştırma

Birleştirilmiş ve ilk biçimsel temizliği yapılmış `input.csv` dosyasını `preprocess.py` ile aynı klasöre yerleştirin. Paket giriş verisini içermez.

```bash
python -m pip install -r requirements.txt
python preprocess.py
```

## Uygulanan işlemler

1. Sütunlar ve kayıt bilgileri kontrol edilir, tekrar eden yorum kimlikleri elenir. Metinler HTML, baştaki kullanıcı etiketi ve boşluklar açısından düzenlenir.
2. Boş, yalnızca emoji, sayı, noktalama, bağlantı veya belirli anlamsız karakter dizilerinden oluşan yorumlar ve yanıtlar çıkarılır. Metin içindeki emojiler korunur.
3. Türkçe dışındaki ve dili belirlenemeyen metinler ayıklanır. Dil tespiti için Türkçe kısa ifade sözlüğü, yazım çeşitleri, kelime ve ek kanıtları, İngilizce cümle belirteçleri ve `langdetect` kullanılır. Açık K-pop adları dil kontrolünde gerektiğinde maskelenir; asıl yorum metni değişmez. Belirli tek başına K-pop adları dil bakımından nötr kabul edilir. Modelin ve sözlüğün kararları hatasız değildir; özellikle kısa ve karma dilli metinlerde yanlış sınıflandırma olabilir. Elenen metinler denetim dosyasında tutulur.
4. Geçerli yanıtı kalmayan ana yorumlar elenir. K-pop anahtar kelimeleri önce ana yorumda aranır. Eşleşme yoksa ana yorum ve tüm yanıtları çıkarılır. Eşleşme varsa metin ve dil filtresinden geçen yanıtlar korunur ve kendi anahtar kelimeleri belirlenir.
5. `kpop_ana_yorum`, `kpop_ifadeli_reply` ve `genel_izleyici` kategorileri oluşturulur. Genel izleyici etiketi sadece yanıt metninde K-pop anahtar kelimesi bulunmadığını ifade eder; fandom üyeliği değildir.
6. Kullanıcılar SHA-256 tabanlı takma kimliklerle temsil edilir. Girdideki yanıt hedeflerinden yönlü kenarlar üretilir; öz-yanıtlar ağ kenarlarından çıkarılır. Kullanıcı çiftlerinin yanıt sayıları kenar ağırlığıdır.
7. Ana yorum–yanıt bütünlüğü, kimlik ve kenar tutarlılığı kontrol edilir.

## Çıktılar (`data/`)

- `comments.csv`: filtrelenmiş yorumlar, yanıtlar, anahtar kelimeler ve kategoriler.
- `edges.csv`: yönlü yanıt bağlantıları.
- `weighted.csv`: kullanıcı çiftleri ve yanıt sayısı ağırlıkları.
- `nodes.csv`: kullanıcı düğümleri ve etkileşim sayıları.
- `user_mapping.csv`: takma kimlikler ile mevcut kaynak kimlik bilgileri.
- `filtered_texts.csv`: metin/dil filtresinde elenen kayıtlar ve nedenleri.
- `stats.json`: eleme ve çıktı sayıları.

Duygu sınıflandırması bu kodda yapılmaz. Girdi, kullanıcı eşleştirme ve denetim dosyaları ekip içinde tutulmalıdır. Yanıt hedefleri kaynak veri eşleştirmelerine dayanır. Gerçek veri üzerindeki çıktı sayıları kod çalıştırıldığında belirlenir.

## Depodaki sonuç özeti

Bu dizindeki `stats.json` ekip çalışmasında kaydedilen toplu sonuçları içerir. Bu dosya yeni bir çalıştırmada üretilen `data/stats.json` dosyasından ayrı tutulur. Kod ve bağımlılık dosyası için yukarıdaki komutları `Veri_On_Isleme` dizininden çalıştırın. Girdi ve yerel çıktılar depoya eklenmez.

| Aşama | Kayıt sayısı |
| --- | ---: |
| Birleştirilmiş girdi | 43.926 |
| Metin ve dil filtresinden geçen | 37.880 |
| Konu ve konuşma bütünlüğü filtresinden geçen | 13.387 |
| Son verideki ana yorumlar | 2.281 |
| Son verideki yanıtlar | 11.106 |
| Farklı hesaplar arasındaki yanıtlar | 9.186 |
| Benzersiz yönlü hesap çiftleri | 6.048 |

Duygu analizi için yerel `data/comments.csv` dosyası kullanılır. `data/user_mapping.csv` özgün hesap bilgilerini, `data/filtered_texts.csv` elenen metinleri içerir. Bu dosyaları veya gerçek yorumları GitHub'a yüklemeyin.

## Girdi şeması

Gerekli alanlar `comment_record_key`, `video_id`, `comment_id`, `parent_id`, `is_reply`, `text_clean`, `published_at`, `like_count`, `author_key`, `reply_target_user_key`, `author_id`, `author_name`, `author_key_type`. Yanıt göstergesi `True` veya `False` olmalıdır.
