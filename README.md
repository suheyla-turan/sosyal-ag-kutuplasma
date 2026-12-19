# Çevrimiçi Topluluklarda Dijital Kutuplaşmanın Sosyal Ağ Analizi ile Modellenmesi

BLM4150 dönem projesi. K-pop içerikli Türkçe YouTube yorumlarında kullanıcılar arası yanıt ağı, duygu katmanlı ağırlıklar, topluluk tespiti ve topluluklar arası ittifak/çatışma analizi.

## Hızlı başlangıç

```
pip install -r requirements.txt
# data/sentiment_results.csv dosyasını ekip klasöründen alıp data/ altına koyun
python main.py
```

`main.py` bütün tabloları `outputs/tables`, GEXF dosyalarını `outputs/graphs` altına yeniden üretir. Tam çalıştırma yaklaşık 9 dakika sürer; bunun yaklaşık 7 dakikası `topoloji` aşamasının bootstrap ve rastgele ağ örnekleridir. Seçenekler:

```
python main.py --steps topluluk toplulukarasi    # yalnızca bazı aşamalar
python main.py --out outputs_deneme --quick      # hızlı deneme, ayrı klasöre (topoloji: 50 bootstrap, 5 rastgele örnek)
python main.py --betweenness-k 500               # büyük veride betweenness'i örnekle
```

## Boru hattı

| Aşama | Sorumlu | Kod | Not defteri |
|---|---|---|---|
| `ag` | Ağ inşası | `src/network_construction.py` | `Ag_Insasi_ve_Merkeziyet_Analizi.ipynb` |
| `merkeziyet` | Merkeziyet | `src/centrality_analysis.py` | aynı |
| `disa_aktarim` | Ağ inşası / görsel | `src/graph_export.py` | aynı |
| `topluluk` | 5. üye | `src/community_analysis.py`, `src/fandom_labels.py` | `Louvain_TFIDF_Fandom_Analizi.ipynb` |
| `toplulukarasi` | 6. üye | `src/intercommunity.py` | `Topluluklar_Arasi_Etkilesim_ve_Entegrasyon.ipynb` |
| `ortusme` | Ek bölüm (örtüşen topluluklar) | `src/overlap_analysis.py` | `Ortusen_Topluluklar_Analizi.ipynb` |
| `topoloji` | Ek bölüm (derece dağılımı / güç kanunu, küçük dünya, k-core, gerçek dünya ağı) | `src/advanced_network_analysis.py` | `Ag_Topolojisi_ve_Gercek_Dunya_Analizi.ipynb` |

Her aşamanın devir notu (`*_Devir_Notu.md`) sonuçları, sınırlılıkları ve rapor için hazır cümleleri içerir. Topoloji bölümünün sunum içeriği: `Sunum_Topoloji_Slaytlari.md`.

**Testler:** `python -m pytest tests -q`. Birim testleri ve üretilmiş `topology_*` tablolarının ağ metrikleriyle tutarlılık kontrollerini içerir.

**Tekrarlanabilirlik:** `main.py` kendini `PYTHONHASHSEED=0` ile başlatır; Louvain ve Leiden sabit seed (42) kullanır. Not defterlerini aynı sonuçla çalıştırmak için:
`PYTHONHASHSEED=0 jupyter nbconvert --to notebook --execute --inplace <not_defteri>.ipynb`

## Klasör yapısı

```
main.py                 uçtan uca boru hattı
src/                    ortak kod (not defterleri de buradan import eder)
data/                   girdi verisi (depoda yok, .gitignore)
outputs/tables/         CSV tabloları
outputs/figures/        grafikler (not defterleri üretir)
outputs/graphs/         Gephi GEXF dosyaları
*.ipynb                 her üyenin analiz not defteri
*_Devir_Notu.md         her bölümün devir notu
tests/                  pytest testleri
```

## Git çalışma düzeni ve sürüm birleştirme

**Dallar**
- `main`: her zaman çalışan, `python main.py` ile baştan üretilebilen sürüm. Doğrudan `main`'e commit atılmaz.
- Her üye kendi dalında çalışır: `uye1-veri`, `uye2-duygu`, `uye3-ag`, `uye4-merkeziyet`, `uye5-topluluk`, `uye6-entegrasyon`.

**Birleştirme sırası** veri akışını izler, çünkü her aşamanın çıktısı sonrakinin girdisidir:
veri → duygu → ağ → merkeziyet → topluluk → topluluklar arası.
Bir aşama `main`'e girmeden ona bağlı aşama birleştirilmez. Önceki aşama değişirse sonraki dallar `main`'i kendine çekip (`git merge main`) `main.py`'yi yeniden çalıştırır.

**Pull request kontrol listesi**
1. `python main.py --out outputs_kontrol` hatasız çalışıyor.
2. Değişen tablolar ve rakamlar PR açıklamasında yazılı (rapordaki sayıları etkiler).
3. Not defteri baştan çalıştırılmış, çıktıları güncel.
4. Gerçek kullanıcı adı, kanal kimliği ya da `user_mapping.csv` eklenmemiş.
5. Entegrasyon sorumlusu (6. üye) onayı.

**Çakışmaları önleme**
- Not defterleri (`.ipynb`) satır satır birleştirilemez; her not defterini yalnızca sahibi değiştirir. Ortak kod `src/` altındadır.
- Ortak dosyalar (`main.py`, `src/fandom_labels.py`, `requirements.txt`) entegrasyon sorumlusuyla konuşularak değiştirilir.
- `src/fandom_labels.py` Louvain topluluk numaralarına bağlıdır; topluluk aşamasında seed, γ veya veri değişirse etiketler yeniden yazılmalıdır (`main.py` eksik etiket varsa durur).

**Sürüm etiketleri:** rapor ve sunuma giren sürüm `main` üzerinde etiketlenir (örneğin `git tag v1.0-rapor`), böylece rapordaki her sayı bir commit'e bağlanır.

## Gizlilik

Kullanıcı kimlikleri anonimdir (`u_...`). Veri seti yorum metinleri içerdiği için `data/` depoya girmez ve depo **private** olmalıdır. `outputs/tables/community_sample_comments.csv` örnek yorum metinleri içerir; yorumlarda hitap edilen kişilerin görünen adları geçebilir, rapora alınmadan önce kontrol edilmelidir.
