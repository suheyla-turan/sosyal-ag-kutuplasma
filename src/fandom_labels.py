"""5. uyenin keşifsel fandom etiketleri (Louvain, Gpos, gamma = 1, seed = 42).

Etiketler TF-IDF terimleri, matched_keywords dagilimi ve ornek yorumlara bakilarak
elle verildi. Topluluk numaralari seed / gamma degisirse degisir; o durumda bu
dosya yeniden yazilmalidir.

Her kayit: topluluk -> (baskin fandom/grup, konu, tur, guven)
"""

LABELS = {
 0:  ("BTS / EXO", "Vokal yeteneği tartışması (Jungkook, EXO vokalleri, detone)", "fandomlar arası", "orta"),
 1:  ("BTS (ARMY)", "Koreli erkeklere/yabancılara ilgi ve BTS'e yönelik alaya karşı ARMY savunması", "fandom", "orta"),
 2:  ("Genel K-pop", "K-pop ve Türkçe pop karşılaştırması (şarkı temaları)", "genel", "yüksek"),
 3:  ("BTS (ARMY)", "BTS skandal iddiaları ve özür tartışması", "fandom", "orta"),
 4:  ("Stray Kids (STAY)", "Stray Kids'in cover/yarışma (Kingdom) üzerinden savunulması", "fandom", "yüksek"),
 5:  ("Genel K-pop", "K-pop'ta görünüş mü müzik mi tartışması", "genel", "orta"),
 6:  ("BTS ve BLACKPINK", "ARMY ile BLINK arasında 'grubu sevmeme' çekişmesi", "fandomlar arası", "yüksek"),
 7:  ("BTS ve BLACKPINK", "Solo dönemler, albüm takvimi ve şirket (YG/HYBE) stratejisi", "fandomlar arası", "orta"),
 8:  ("Genel K-pop", "Yabancı dilde (Korece) müzik dinlemenin meşruiyeti", "genel", "yüksek"),
 9:  ("NewJeans / HYBE", "NewJeans, HYBE ve Min Hee-jin anlaşmazlığı (NewJeans tarafı)", "fandom", "yüksek"),
 10: ("Lizkook / BangtanPink", "Lisa-Jungkook (Lizkook) ship hayranları", "fandom", "yüksek"),
 11: ("Genel K-pop", "Yabancı müzik ve K-pop dinleyicisi hakkında genelleme tartışması", "genel", "orta"),
 12: ("BangtanPink / Taekook", "BangtanPink ve Taekook ship çatışması", "fandomlar arası", "yüksek"),
 13: ("BLACKPINK (Lisa) ve TWICE", "Victoria's Secret sahnesi: Lisa ve TWICE karşılaştırması", "fandomlar arası", "yüksek"),
 14: ("BLACKPINK (Jennie)", "En iyi kadın rapçi: Jennie ve Soyeon karşılaştırması", "fandomlar arası", "yüksek"),
 15: ("Genel K-pop", "Şarkı sözü ve klip içeriği üzerinden ahlak tartışması", "genel", "orta"),
 16: ("EXO / BLACKPINK (Rosé)", "Vokal karşılaştırması (Rosé, EXO, Dreamcatcher)", "fandomlar arası", "orta"),
 17: ("NewJeans / HYBE", "NewJeans'in HYBE ile sözleşme anlaşmazlığı", "fandom", "yüksek"),
 18: ("KATSEYE", "Manon ve Lara üzerinden ırkçılık tartışması", "fandom", "yüksek"),
 19: ("BTS (ARMY)", "BTS fanlarının toplumda nasıl görüldüğü", "fandom", "orta"),
 20: ("BLACKPINK (BLINK)", "Lisa ve Jennie'nin solo ödül konuşmasında BLINK'e teşekkür tartışması", "fandom", "yüksek"),
 21: ("LE SSERAFIM / HYBE", "LE SSERAFIM üyeleri (Sakura, Eunchae, Kazuha) tartışması", "fandom", "orta"),
 22: ("BTS", "'BTS profilli' fanlarla alay ve buna verilen destek", "genel", "düşük"),
 23: ("TWICE (Momo)", "Dans analizi: bale bakış açısıyla Momo ve idol dansları", "fandom", "yüksek"),
 24: ("Stray Kids (Felix)", "Felix'in derin sesi şaşkınlığı (STAY)", "fandom", "yüksek"),
 25: ("BTS (ARMY)", "Belirsiz: ARMY kimliği ve alıntı sözler", "fandom", "düşük"),
 26: ("BTS / SKZ / TXT / ENHYPEN", "Yıl sonu ödüllerini kimin hak ettiği", "fandomlar arası", "orta"),
 27: ("TWICE ve BLACKPINK", "Canlı performans ve canlı vokal karşılaştırması", "fandomlar arası", "yüksek"),
 28: ("Genel K-pop", "Fan davranışı eleştirisi ('oppacılar', idolle evlenme hayalleri)", "genel", "yüksek"),
 29: ("Stray Kids (STAY)", "Stray Kids yayın izleyicileri (Felix, Bang Chan)", "fandom", "orta"),
 30: ("NewJeans / HYBE", "K-pop kanalına içerik geri bildirimi (NewJeans/HYBE videoları)", "genel", "orta"),
 31: ("TWICE (ONCE)", "TWICE üyeleri ve bias sohbeti", "fandom", "yüksek"),
 32: ("Stray Kids", "Stray Kids'in popülerliği hak edip etmediği", "fandom", "yüksek"),
 33: ("BLACKPINK (Jennie)", "Jennie'nin marka/reklam yüzü olması tartışması", "fandom", "yüksek"),
 34: ("TWICE (ONCE)", "TWICE'a yeni başlayanlar ve bias seçimi", "fandom", "yüksek"),
 35: ("BLACKPINK", "Kanal izleyicilerinin istek ve teşekkürleri", "genel", "orta"),
 36: ("TWICE ve BLACKPINK", "En başarılı kız grubu: TWICE ve BLACKPINK (ONCE tarafı)", "fandomlar arası", "yüksek"),
 37: ("ENHYPEN ve Stray Kids", "ENHYPEN ve Stray Kids ödül/başarı karşılaştırması", "fandomlar arası", "yüksek"),
 38: ("Genel K-pop", "Erkek idollerin görünüşü (makyaj) ve toplumsal cinsiyet önyargısı", "genel", "yüksek"),
 39: ("TWICE ve BLACKPINK", "Ödül ve popülerlik: TWICE ve BLACKPINK", "fandomlar arası", "yüksek"),
 40: ("BTS (ARMY)", "ARMY'nin yaş ve klişe eleştirilerine karşı 'hepimiz aynı değiliz' tepkisi", "fandom", "yüksek"),
}