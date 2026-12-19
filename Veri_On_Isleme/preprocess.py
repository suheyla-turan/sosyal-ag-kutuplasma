"""K-pop toplulukları sosyal ağ analizi: tek CSV girdisi ve tek Python kodu.

Bu kodun yaptığı işlemler (sırasıyla):
1. Girdiyi denetler, tekrar eden kayıtları ayıklar, metinleri düzenler.
2. Boş, yalnızca emoji içeren, anlamsız ve Türkçe olmadığı belirlenen veya dili belirsiz metinleri eler.
   Metin içindeki emojileri korur; dil tespitinde Türkçe sözlük ve bağlam kontrolü kullanır.
   Belirli açık K-pop adları dil bakımından nötr kabul edilir.
   Geçerli yanıtı kalmayan ana yorumları eler.
3. Ana yorumların ve yanıtların K-pop anahtar kelimelerini ayrı ayrı bulur.
4. Ana yorumda K-pop anahtar kelimesi yoksa bütün konuşmayı eler.
5. Ana yorumda K-pop anahtar kelimesi varsa metin ve dil filtresinden geçen yanıtları korur;
   yanıtın kendi metninde anahtar kelime bulunması şart değildir.
6. Kendi metninde anahtar kelime olmayan yanıtları 'genel_izleyici'
   olarak işaretler (bu, gerçek fandom üyeliği bilgisi değildir).
7. Yorumları, kullanıcı düğümlerini, yönlü kenarları ve ağırlıkları kaydeder.
8. Anonim kullanıcı kimlikleri ile kaynak kimliklerin eşleştirme dosyasını
   oluşturur; kayıt sayılarını ve bağlantı tutarlılığını kontrol eder.

Girdi: input.csv (önceden birleştirilmiş ve ilk biçimsel temizliği yapılmış veri).
Çıktı: data klasöründeki CSV ve istatistik dosyaları.
Bu aşamada duygu sınıflandırması veya kullanıcı fandomu tahmini yapılmaz.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

import pandas as pd
from langdetect import detect_langs, DetectorFactory, LangDetectException

# Dil tespitinin her çalıştırmada aynı sonucu vermesi için.
DetectorFactory.seed = 0


# Anahtar sözcük kanıtını ayrı etiketler olarak tutarız. Bu etiketler kullanıcının
# taraftar/fandom kimliği DEĞİLDİR; yalnızca metinde geçen adlardır.
ALIASES: dict[str, list[str]] = {
    "KPOP": ["kpop", "k-pop", "k pop", "korean pop", "ke-pop"],
    "BTS": ["bts", "bangtan", "bangtan boys", "b t s", "betese", "betesee"],
    "ARMY": ["army", "armys"],
    "BLACKPINK": [
        "blackpink", "black pink", "blac pink", "blacpink", "blakpink",
        "blacpnk", "blak pink", "bilack pink", "bilackpink",
        "blackpinkk", "blakpınk", "blacpınk",
    ],
    "BLINK": ["blink", "blinks"],
    "TWICE": ["twice", "tvice"],
    "ONCE": ["once"],
    "STRAY_KIDS": ["stray kids", "straykids", "skz", "stray kidz", "stary kids", "streykids"],
    "STAY": ["stay", "stays"],
    "AESPA": ["aespa"],
    "NEWJEANS": ["newjeans", "new jeans", "njz"],
    "BUNNIES": ["bunnies"],
    "LE_SSERAFIM": ["le sserafim", "lesserafim", "le-sserafim"],
    "FEARNOT": ["fearnot", "fear not"],
    "IVE": ["ive"],
    "DIVE": ["dive"],
    "ITZY": ["itzy"],
    "MIDZY": ["midzy"],
    "TXT": ["txt", "tomorrow x together"],
    "MOA": ["moa"],
    "ENHYPEN": ["enhypen"],
    "ENGENE": ["engene"],
    "SEVENTEEN": ["seventeen", "svt"],
    "CARAT": ["carat"],
    "NCT": ["nct", "nct 127", "nct dream"],
    "NCTZEN": ["nctzen"],
    "EXO": ["exo"],
    "EXOL": ["exol", "exo-l"],
    "2NE1": ["2ne1"],
    "BIGBANG": ["bigbang", "big bang"],
    "BABYMONSTER": ["babymonster", "baby monster", "baemon"],
    "KATSEYE": ["katseye", "kateseye", "katzeye"],
    "EYEKON": ["eyekon"],
    "GIDLE": ["gidle", "g-idle", "(g)i-dle", "(g)idle"],
    "NEVERLAND": ["neverland"],
    "MAMAMOO": ["mamamoo"],
    "RED_VELVET": ["red velvet", "redvelvet"],
    "REVELUV": ["reveluv"],
    "ATEEZ": ["ateez"],
    "ATINY": ["atiny"],
    "GOT7": ["got7"],
    "SHINEE": ["shinee"],
    "TREASURE": ["treasure"],
    "NMIXX": ["nmixx"],
    "ILLIT": ["illit"],
    "MONSTA_X": ["monsta x", "monstax"],
    "VIXX": ["vixx"],
    "LOONA": ["loona"],
    "SNSD": ["snsd", "girls generation"],
    "GFRIEND": ["gfriend", "g friend"],
    "XLOV": ["xlov"],
    "JENNIE": ["jennie", "jenniee", "jenie", "jeenie", "jenni", "jennyi"],
    "JISOO": ["jisoo", "jiso", "jissu"],
    "ROSE": ["rosé", "rose"],
    "LISA": ["lisa"],
    "JUNGKOOK": ["jungkook", "jungkuk", "jung kook", "junkook", "jungkok"],
    "JIMIN": ["jimin"],
    "TAEHYUNG": ["taehyung", "taeyhung", "taehung"],
    "NAMJOON": ["namjoon"],
    "JHOPE": ["j-hope", "jhope", "j hope", "hoseok"],
    "YOONGI": ["yoongi", "suga", "yongi", "yoon gi"],
    "FELIX": ["felix"],
    "HYUNJIN": ["hyunjin"],
    "BANGCHAN": ["bangchan", "bang chan"],
    "SEUNGMIN": ["seungmin"],
    "CHANGBIN": ["changbin"],
    "LEE_KNOW": ["lee know", "leeknow"],
    "HAN_JISUNG": ["han jisung"],
    "JEONGIN": ["jeongin"],
    "SEOKJIN": ["seokjin"],
    "NAYEON": ["nayeon"],
    "HYEIN": ["hyein"],
    "HAERIN": ["haerin"],
    "HANNI": ["hanni"],
    "MINJI": ["minji"],
    "YOONCHAE": ["yoonchae"],
    "KAZUHA": ["kazuha"],
    "HYBE": ["hybe"],
    "ADOR": ["ador"],
    "MIN_HEE_JIN": ["min hee jin", "min hee-jin", "min heejin", "min hejin", "min hae jin"],
    "MHJ": ["mhj"],
    "BANGTANPINK": ["bangtanpink"],
    "LIZKOOK": ["lizkook", "liskook"],
    "TAENNIE": ["taennie", "taejenn", "taejennie"],
    "TAEKOOK": ["taekook"],
    "JENKAI": ["jenkai"],
    "JIROSE": ["jirose", "rosjimin"],
    "TZUYU": ["tzuyu"],
    "SOOJIN": ["soojin"],
    "MANON": ["manon"],
    "DANIELA": ["daniela"],
    "SAKURA": ["sakura"],
    "YEONJUN": ["yeonjun"],
    "TAEYANG": ["taeyang"],
    "SULLI": ["sulli"],
    "HYUNA": ["hyuna"],
}

# Tipik Türkçe çekim eklerini tanır. keyfi alt dizgi araması yapmayız.
SUFFIX = r"(?:lar|ler|lara|lere|lardan|lerden|lari|leri|larla|lerle|nin|nın|nun|nün|in|ın|un|ün|yi|yı|yu|yü|ye|ya|de|da|den|dan|ten|tan|te|ta|im|ım|um|üm|iyim|iyim|yim|yız|yiz|yuz|yüz|u|ü|i|ı|e|a|si|sı|su|sü)?"
LEADING_MENTIONS = re.compile(r"^\s*(?:@[\w.\-]+[,:]?\s*)+", re.UNICODE)
HAS_LETTER = re.compile(r"[a-zA-ZçğıöşüÇĞİÖŞÜ]{2,}")

# "Chan", "JK" ve "Jin" gibi kısa isimler farklı bağlamlarda da geçebilir.
# Bu nedenle yalnızca açık bir müzik/idol bağlamı içerenlerde kabul edilir;
# diğer örnekler manuel kontrol için ayrı tutulur.
AMBIGUOUS_IDOL_NAMES = {
    "BANGCHAN": ("chan",),
    "JUNGKOOK": ("jk",),
    "SEOKJIN": ("jin",),
}
STRONG_MUSIC_CONTEXT = re.compile(
    r"(?<!\w)(?:idol\w*|grup\w*|üye\w*|uye\w*|şark\w*|sark\w*|solo\w*|vokal\w*|"
    r"rap\w*|kore\w*|bias\w*|fan\w*|fandom\w*|performans\w*|"
    r"sahne\w*|ses\w*|yetenek\w*|dans\w*|skandal\w*|"
    r"skz|stay|army|blink|bts|blackpink|kpop|k-pop)\b"
)


def normalized_for_detection(s: str) -> str:
    # Türkçedeki "önce" sözcüğü ONCE fandomuna dönüşmemeli.
    return str(s).casefold().replace("ı", "i").replace("\u0307", "")


def make_patterns() -> dict[str, re.Pattern]:
    compiled = {}
    for tag, forms in ALIASES.items():
        aliases = sorted((re.escape(normalized_for_detection(x)).replace(r"\ ", r"\s+")
                          for x in forms), key=len, reverse=True)
        suffix = SUFFIX
        if tag == "ONCE":
            # oncesi, onceden vb. günlük ifadeler fandom değildir.
            suffix = r"(?:ler|lar|lere|lara|lerden|lardan|yim|yiz|yız|nin|lara|lere)?"
        expr = r"(?<![\w])(?:" + "|".join(aliases) + r")" + r"(?:[’']?" + suffix + r")?(?![\w])"
        compiled[tag] = re.compile(expr, re.UNICODE)
    return compiled


PATTERNS = make_patterns()


def detection_body(text: str) -> str:
    # Başta @blink123 varsa bu kişinin metinle BLINK'i andığı anlamına gelmez.
    return LEADING_MENTIONS.sub("", str(text)).strip()


def tags_in(text: str) -> tuple[str, ...]:
    body = detection_body(text)
    t = normalized_for_detection(body)
    # Boşlukları tekilleştir; kelime eşleşmeleri satır sonuna da duyarlıdır.
    t = re.sub(r"\s+", " ", t)
    found = [tag for tag, pat in PATTERNS.items() if pat.search(t)]
    if STRONG_MUSIC_CONTEXT.search(t) and "jackie chan" not in t:
        for tag, forms in AMBIGUOUS_IDOL_NAMES.items():
            if tag not in found and any(re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", t)
                                        for form in forms):
                found.append(tag)
    # Türkçe 'önce' sözcüğü bazen aksansız 'once' yazılır. Bunu ONCE
    # fandomuyla karıştırmamak için ek bağlam arıyoruz.
    if "ONCE" in found and "TWICE" not in found:
        upper_fandom = bool(re.search(r"(?<!\w)ONCE(?!\w)", body))
        fan_context = bool(re.search(r"\b(?:bias|fandom|fani|fanı|fan|olmak|üyeyim|stan)\b", t))
        inflected = bool(re.search(r"(?<!\w)once(?:[’']?(?:yim|yiz|yız|im|ım|lar|ler|lara|lere|nin))(?!\w)", t))
        if not (upper_fandom or fan_context or inflected):
            found.remove("ONCE")
    return tuple(found)


def meaningful(text: str) -> bool:
    body = normalized_for_detection(detection_body(text))
    body = re.sub(r"https?://\S+|www\.\S+|@[\w.\-]+|\[url\]", " ", body, flags=re.I).strip()
    if not HAS_LETTER.search(body):
        return False
    # Yalnızca kahkaha, klavye karışımı veya tekrar eden harfler.
    words = re.findall(r"[a-zçğıöşü]+", body)
    if not words:
        return False
    if all(re.fullmatch(r"(?:sj|js|ks|sk|ha|ah){3,}|(.)\1{3,}", w) for w in words):
        return False
    if len(words) == 1 and len(words[0]) >= 7:
        w = words[0]
        if sum(ch in "aeıioöuü" for ch in w) / len(w) < 0.17:
            return False
    return True


# Dil tespiti için günlük Türkçe ifadeler ve yazım çeşitleri.
# Bu sözlük yalnızca dil kontrolünde kullanılır; konu etiketlerini değiştirmez.
SHORT_TR = {
    "evet", "hayır", "aynen", "aynen öyle", "bence de", "bende", "bencede",
    "katılıyorum", "katılmıyorum", "haklısın", "çok güzel", "çok iyi", "doğru",
    "kesinlikle", "teşekkürler", "teşekkür ederim", "tamam", "tmm", "yok",
    "olur", "olmaz", "neden", "ne", "nasıl", "bilmiyorum", "gerçekten",
    "çok güzel olmuş", "seni seviyorum", "ben de", "haklı", "maalesef",
    "tabii", "tabi", "tabiki", "tabikide", "tabii ki", "sağ ol", "sağol",
    "helal", "inşallah", "bence", "çok doğru", "ne alaka", "haklısınız",
    "harika", "mükemmel", "aynen ya", "ayn", "aynen kanka", "harbi ya",
    "harbi", "oha", "ayyy", "abi", "abla", "kanka", "yuh", "aynen öyle ya",
    "bana da", "komik mi lan", "yok artık", "erken geldim", "ilk", "birinci",
    "lütfen", "çok komik", "güzel", "efsane", "saçma", "aynen öyle", "üzüldüm",
    "tebrikler", "olsun", "olmuş", "olmamış", "bilemiyorum", "anlamadım",
}

# Açık Türkçe kelimeler; birden fazla bağımsız kanıt aranır.
TR_STRONG = set("""aynen bence bende bencede tabiki tabikide tabii tabi kanka abi abla
    cok guzel kotu iyi harika mukemmel sacma hakli haklisin haklisiniz gercekten
    kesinlikle cunku lutfen tesekkur tesekkurler sagol maalesef insallah
    seviyorum seviyor sevmiyorum sevmiyor sevindim uzuldum bilmiyorum biliyorum
    anlamadim anladim dusunuyorum dusunmuyorum katiliyorum katilmiyorum
    diyorum diyorsun diyor dedim dedin dedi demis demek demissin
    degil degilim degilsin degiller neden nasil nerde nerede nereden
    hayir evet tamam tmm yok artik zaten sadece herkes kimse hic hicbir
    baska yine hala ayni boyle soyle oyle iste yani mesela ama fakat
    arkadaslar arkadas kardes kizlar kiz erkek insanlar insan
    video videoyu videoda sarki sarkiyi sarkilari grup grubu gruplar
    uyeleri uyesi uye dansi sesi yetenekli basarili basarisiz
    yapmis yapmamis yapti yapiyor yapacak yaptigi yaptiklari
    olmus olmamis oluyor olacak olur olmaz olan oldugu olduklari
    geldim geldi gelsin gelmeli gelmiyor gitme gitti izledim izleyin
    izlemedim izliyorum izleyebilecegin dinle dinleyin dinledim dinliyorum
    soyledi soylemis soyluyor konusuyor bekliyorum bekliyordum
    baksana bakiyorum komik guluyorum gulmek sonuna sonunda sonsuza
    kadar birsey bisey sey biraz bide bidaha once sonra simdi bugun
    yarin gecen erken yeni eski enaz asla galiba sanirim sanmiyorum
    bilmem harbi oha ulan lan olm nolur nolursun nolu noluurr
    haketmiyor hakediyor haketti haketmis linc lincleri lincliyor
    istifa etti ediyordu evlenelim misin misiniz miyim miyiz
    diye icin gore ustune altinda arada turkiye turk turkce
    kacinci kac ilk birinci ikisi ikisini ikiside sence sizce
    sesleri sesini vokali yetenegi performansi dogru yanlis
    alaka sacmalama sacmaliyorsun anlat anlatma anlatiyon
    sansli sanssiz kimseye kimsenin bazilari kisisel kendi
    sevgi saygi guzelmis mukemmelmis hakliymis""".split())
TR_WEAK = set("ben sen biz siz onlar beni seni bizi sizi bana sana bize size benim senin bizim sizin bu su o bir iki de da mi mu hem ve ile ne kim her en var yok ya ki ise eger".split())
# İngilizce cümlelerdeki dilbilgisel belirteçler; tek bir yabancı kelime eleme nedeni değildir.
EN_MARKERS = set("the this that these those is are was were am be been being i you your yours she he they we our their my me him her them it its not dont doesnt didnt cant cannot can could would should will have has had do does did what which who where when why how with without from for to of in on and but love like best please thanks thank really very more most because just want know song group voice better think so much many amazing beautiful nice".split())


def fold_tr(text: str) -> str:
    return text.casefold().replace("\u0307", "").translate(str.maketrans("çğıöşü", "cgiosu"))


def word_forms(word: str) -> set[str]:
    # 'guzellll', 'yaaa', 'geldimmm' gibi sosyal medya yazımlarını tanı.
    return {word, re.sub(r"(.)\1{2,}", r"\1", word),
            re.sub(r"(.)\1{2,}", r"\1\1", word)}


SHORT_TR_FOLDED = {fold_tr(s) for s in SHORT_TR}
# Yalnızca açık K-pop adları maskelenir. İngilizceyle ortak adlar maskelenmez.
AMBIGUOUS_LANGUAGE_TAGS = {"ARMY", "BLINK", "ONCE", "STAY", "IVE", "DIVE", "MOA",
                           "CARAT", "TREASURE", "ROSE", "LISA", "SEVENTEEN",
                           "TWICE", "NEVERLAND", "RED_VELVET", "BUNNIES", "TXT"}
LANGUAGE_NAMES = sorted({fold_tr(name) for tag, names in ALIASES.items()
                         if tag not in AMBIGUOUS_LANGUAGE_TAGS for name in names},
                        key=len, reverse=True)
NAME_PATTERN = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in LANGUAGE_NAMES) + r")(?!\w)")
NEUTRAL_NAMES = {"bts", "blackpink", "black pink", "twice", "stray kids", "skz",
                 "aespa", "newjeans", "new jeans", "jungkook", "jimin", "jennie",
                 "jisoo", "yoongi", "taehyung", "enhypen", "itzy", "le sserafim",
                 "babymonster", "kpop", "k pop"}


def language_status(text: str) -> str:
    # Emoji, URL ve kullanıcı etiketleri sadece dil tespitinden çıkarılır.
    # comment_text sütunundaki emojiler ve özgün yazım korunur.
    body = re.sub(r"https?://\S+|www\.\S+|@[\w.\-]+|\[URL\]", " ", text, flags=re.I)
    body = " ".join(re.findall(r"[^\W\d_]+", body, flags=re.UNICODE)).lower().replace("\u0307", "")
    norm = fold_tr(body)
    if not norm:
        return "belirsiz"
    if norm in NEUTRAL_NAMES:
        return "notr_isim"
    if norm in SHORT_TR_FOLDED or re.sub(r"(.)\1{2,}", r"\1", norm) in SHORT_TR_FOLDED:
        return "tr_sozluk"

    masked = NAME_PATTERN.sub(" ", norm)
    # Ayrı yazılmış Türkçe nesne eki: ör. Bende BLACKPINK i.
    if re.match(r"^(?:bende|ben de|bence)\b", norm):
        masked = re.sub(r"\s+i$", "", masked)
    words = masked.split()
    strong = {w for w in words if word_forms(w) & TR_STRONG}
    weak = {w for w in words if word_forms(w) & TR_WEAK}
    en = {w for w in words if w in EN_MARKERS}
    # Türkçe yazım ekleri tek başına yeterli değildir, sözlüğü destekler.
    tr_suffix = {w for w in words if len(w) >= 6 and re.search(
        r"(?:iyorum|iyorsun|iyoruz|iyorlar|miyorum|miyorsun|misiniz|siniz|sinizdir|digini|dugunu|dikleri|acagim|ecegim|acaksin|eceksin|maliyim|meliyim|mislar|muslar|larimiz|lerimiz)$", w)}
    tr_chars = bool(re.search(r"[çğıöşü]", body))
    # Açık İngilizce cümlelerde tek tük Türkçe benzerlikler yeterli sayılmaz.
    # Türkçe-İngilizce karışık yorumlarda açık Türkçe anlatım korunur.
    english_sentence = len(en) >= 3 and len(en) >= max(3, len(strong) + len(weak) + 2)
    if english_sentence and len(strong) < 2 and not tr_suffix:
        return "en"
    if (re.search(r"\bhem\s+.+?\s+hem\b", norm) and not en) or (len(strong) >= 2 or (strong and (weak or tr_suffix or tr_chars))
            or (tr_suffix and (weak or tr_chars))
            or (len(weak) >= 3 and tr_chars)):
        return "tr_sozluk"
    # Kısa cevaplarda, grup adları çıkarıldıktan sonra kalan tek açık Türkçe
    # sözcüğü veya kısa Türkçe ifadeyi koru. 'please', 'love' vb. engel olur.
    if strong and len(words) <= 3 and not en and all(
            (word_forms(w) & (TR_STRONG | TR_WEAK)) or w in tr_suffix for w in words):
        return "tr_sozluk"

    # Dil modeli küçük harfli özgün metinde çalışır; Türkçe karakterleri silmeyiz.
    # İkinci denemede açık K-pop adlarını kaldırıp kalan dil bağlamını ölçeriz.
    # Maskeyi özgün metne taşımak için kelime sınırlarını koruyan Unicode desen.
    candidates = [body]
    if masked.strip() and masked.split() != norm.split():
        # fold_tr her harfi tek harfe çevirir; aynı konumlardaki adları çıkar.
        chars = list(body)
        if len(body) == len(norm):
            for match in NAME_PATTERN.finditer(norm):
                chars[match.start():match.end()] = " " * (match.end() - match.start())
            cleaned = " ".join("".join(chars).split())
            if cleaned:
                candidates.append(cleaned)
    results = []
    for candidate in dict.fromkeys(candidates):
        try:
            scores = detect_langs(candidate)
        except LangDetectException:
            continue
        if scores:
            results.append(scores)
    for scores in results:
        top = scores[0]
        if top.lang == "tr" and (top.prob >= 0.65 or ((strong or tr_suffix) and top.prob >= 0.45)):
            return "tr"
    if (strong or tr_suffix) and not english_sentence and any(
            item.lang == "tr" and item.prob >= 0.25 for scores in results for item in scores):
        return "tr_sozluk"
    # Kesin karar verilemeyen metinler ana analizden ayrı denetim dosyasına gider.
    if results:
        top = results[-1][0]
        if top.lang != "tr" and top.prob >= 0.80:
            return top.lang
    return "belirsiz"

def tidy_nlp_text(text: str) -> str:
    s = detection_body(html.unescape(str(text)))
    return re.sub(r"\s+", " ", s).strip()


def anon_id(key: str) -> str:
    return "u_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]


def main(input_path: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(input_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    required_cols = {
        "comment_record_key", "video_id", "comment_id", "parent_id", "is_reply",
        "text_clean", "published_at", "like_count", "author_key",
        "reply_target_user_key", "author_id", "author_name", "author_key_type",
    }
    missing = required_cols - set(d.columns)
    if missing:
        raise ValueError(f"Girdi dosyasında eksik sütunlar: {sorted(missing)}")

    original_count = len(d)
    duplicated = int(d.comment_record_key.duplicated().sum())
    d = d.drop_duplicates("comment_record_key", keep="first").reset_index(drop=True)
    if not d.is_reply.isin(["True", "False"]).all():
        raise ValueError("is_reply yalnızca True veya False olmalı")

    # Önceden birleştirilmiş ve normalize edilmiş aşama-1 CSV'de kalan
    # biçimsel sorunları gideriyoruz; özgün yorum kimliklerini değiştirmiyoruz.
    d["comment_text"] = d.text_clean.map(tidy_nlp_text)
    d["user_id"] = d.author_key.map(anon_id)
    d["target_user_id"] = d.reply_target_user_key.map(
        lambda key: anon_id(key) if key else ""
    )
    dates = pd.to_datetime(d.published_at, utc=True, errors="coerce")
    likes = pd.to_numeric(d.like_count, errors="coerce")
    good = (
        d.video_id.ne("") & d.author_key.ne("") & d.comment_record_key.ne("")
        & dates.notna() & likes.notna() & likes.ge(0)
        & (d.is_reply.eq("False") | (
            d.is_reply.eq("True") & d.parent_id.ne("")
            & d.reply_target_user_key.ne("")
        ))
    )
    d["published_at"] = dates.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    d["like_count"] = likes.where(likes.notna() & likes.ge(0) & likes.mod(1).eq(0)).astype("Int64").astype(str)
    good = good & likes.mod(1).eq(0)

    # Metin ve dil filtreleri ana yorumlara ve reply'lara eşit uygulanır.
    valid_metadata = good.copy()
    text_ok = d.comment_text.map(meaningful)
    language = pd.Series("incelenmedi", index=d.index, dtype=str)
    eligible = good & text_ok
    # Aynı metni tekrar tekrar sınıflandırmayalım.
    unique_texts = d.loc[eligible, "comment_text"].unique()
    language_cache = {t: language_status(t) for t in unique_texts}
    language.loc[eligible] = d.loc[eligible, "comment_text"].map(language_cache)
    good = eligible & language.isin(["tr", "tr_sozluk", "notr_isim"])
    removed_language = language.loc[eligible & ~good].value_counts().to_dict()
    # Belirsiz dil kararları dahil elenen metinlerin denetim dosyası.
    audit = d.loc[valid_metadata & ~good, ["comment_record_key", "is_reply", "comment_text"]].copy()
    audit["eleme_nedeni"] = language.loc[audit.index].map(lambda x: "bos_veya_anlamsiz" if x == "incelenmedi" else "dil_" + x)
    audit.to_csv(output_dir / "filtered_texts.csv", index=False, encoding="utf-8-sig")

    # 1. Önce ANA YORUMUN reply'ı var mı diye bakıyoruz.
    # Konu etiketi olmayan reply da burada gerçek bir bağlantı sayılır.
    all_roots = d.loc[
        good & d.is_reply.eq("False") & d.comment_id.ne("")
    ].copy()
    all_replies = d.loc[good & d.is_reply.eq("True")].copy()
    replied_parent_ids = set(zip(all_replies.video_id, all_replies.parent_id))
    with_reply = [
        (video, comment_id) in replied_parent_ids
        for video, comment_id in zip(all_roots.video_id, all_roots.comment_id)
    ]
    roots_with_reply = all_roots.loc[with_reply].copy()

    # 2. Önce reply alan ana yorumlarda K-pop kelimelerini eşleştiriyoruz.
    # Yalnızca kabul edilen ana yorumların cevaplarını etiketliyoruz.
    roots_with_reply["topic_tags"] = roots_with_reply.comment_text.map(tags_in)
    roots_with_reply["matched_keywords"] = roots_with_reply.topic_tags.map(
        lambda tags: "|".join(tags)
    )
    # 3. Ana yorumda K-pop matched_keywords yoksa konuşma tamamen elenir.
    # Reply'ın kendisinde BTS vb. yazması ana yorumu kurtarmaz.
    roots = roots_with_reply.loc[roots_with_reply.topic_tags.map(bool)].copy()
    root_map = {
        (item.video_id, item.comment_id):
            (item.comment_record_key, item.matched_keywords)
        for item in roots.itertuples(index=False)
    }
    linked = [
        root_map.get((video, parent), ("", ""))
        for video, parent in zip(all_replies.video_id, all_replies.parent_id)
    ]
    all_replies["parent_record_key"] = [pair[0] for pair in linked]
    all_replies["parent_keywords"] = [pair[1] for pair in linked]
    replies = all_replies.loc[all_replies.parent_record_key.ne("")].copy()
    replies["topic_tags"] = replies.comment_text.map(tags_in)
    replies["matched_keywords"] = replies.topic_tags.map(
        lambda tags: "|".join(tags)
    )

    # 4. K-pop ana yorumu varsa metin ve dil filtresinden geçen reply'ları koruyoruz.
    # Reply'ın matched_keywords boş olsa bile dışarı atmıyoruz.
    roots = roots.loc[
        roots.comment_record_key.isin(replies.parent_record_key)
    ].copy()
    accepted_roots = set(roots.comment_record_key)
    replies = replies.loc[
        replies.parent_record_key.isin(accepted_roots)
    ].copy()
    roots["parent_record_key"] = ""
    roots["parent_keywords"] = ""
    roots["target_user_id"] = ""
    roots["yorum_kategorisi"] = "kpop_ana_yorum"
    replies["yorum_kategorisi"] = [
        "kpop_ifadeli_reply" if bool(tags) else "genel_izleyici"
        for tags in replies.topic_tags
    ]

    # Genel izleyici yalnızca reply METNİNDE anahtar sözcük bulunmadığını
    # belirtir. Kullanıcının gerçek fandom üyeliği hakkında hüküm vermez.
    # Duygu analizine ait model etiketleri henüz üretilmiyor.
    comment_columns = [
        "comment_record_key", "video_id", "user_id", "is_reply", "parent_id",
        "target_user_id", "published_at", "like_count", "comment_text",
        "matched_keywords", "parent_keywords", "parent_record_key", "yorum_kategorisi",
    ]
    comments = pd.concat(
        [roots[comment_columns], replies[comment_columns]],
        ignore_index=True,
    ).sort_values(
        ["video_id", "published_at", "comment_record_key"], kind="stable"
    ).reset_index(drop=True)

    # Kullanıcılar arası ağda öz-yanıtı (self-loop) ayrı kullanıcı etkileşimi
    # saymıyoruz. Yalnızca metin ve dil filtresinden geçen reply kayıtları kullanılır.
    edge_rows = replies.loc[
        replies.parent_record_key.isin(accepted_roots)
        & replies.user_id.ne(replies.target_user_id)
    ].copy()
    edges = edge_rows.rename(
        columns={"comment_record_key": "reply_record_key",
                 "user_id": "source_user", "target_user_id": "target_user"}
    )[
        ["reply_record_key", "source_user", "target_user",
         "parent_record_key", "video_id"]
    ].copy()
    # Ağdaki bu reply'ların hepsi ana yorum+reply dosyasında bulunur.
    edges = edges.sort_values(
        ["video_id", "reply_record_key"], kind="stable"
    ).reset_index(drop=True)
    weighted = (
        edges.groupby(["source_user", "target_user"], as_index=False)
        .agg(weight=("reply_record_key", "size"),
             video_count=("video_id", "nunique"))
    )
    user_counts = comments.groupby("user_id").agg(
        comment_count=("comment_record_key", "size"),
        video_count=("video_id", "nunique"),
    )
    sent = edges.source_user.value_counts().rename("sent_replies")
    received = edges.target_user.value_counts().rename("received_replies")
    all_users = pd.Index(
        sorted(set(comments.user_id) | set(edges.source_user)
               | set(edges.target_user)), name="user_id"
    )
    nodes = (
        pd.DataFrame(index=all_users).join([user_counts, sent, received])
        .fillna(0).astype(int).reset_index()
    )

    # Takma kullanıcı kimliği, özgün YouTube kimliği ve görünen adı eşleştirme.
    # Bu dosya araştırma ekibine özeldir; kullanıcı adları herkese açık
    # raporda ya da GitHub deposunda yayımlanmamalıdır.
    # Bazı kaynaklarda gerçek YouTube kimliği veya kullanıcı adı yoktur.
    # Bulunmayan değerleri olduğu gibi boş bırakıyoruz.
    identity_rows = d.loc[
        d.user_id.isin(all_users),
        ["user_id", "author_key", "author_id", "author_name", "author_key_type"],
    ].copy()
    # Tek bir kullanıcı birden çok yorum yazmışsa dolu kullanıcı adı/ID'si
    # bulunan satırı tercih ederek kullanıcı başına tek eşleştirme tutarız.
    identity_rows["identity_details"] = (
        identity_rows.author_id.ne("").astype(int)
        + identity_rows.author_name.ne("").astype(int)
    )
    user_mapping = (
        identity_rows.sort_values("identity_details", ascending=False, kind="stable")
        .drop_duplicates("user_id", keep="first")
        .drop(columns="identity_details")
        .sort_values("user_id", kind="stable")
        .reset_index(drop=True)
    )

    # Bazı hedef kullanıcıların kendi yorumu filtrelenmiş olabilir.
    # Hedef kimliği kaynak kayıtta varsa aynı anonim kimlikle eşleştiriyoruz.
    absent_users = set(nodes.user_id) - set(user_mapping.user_id)
    if absent_users:
        target_keys = dict(zip(d.target_user_id, d.reply_target_user_key))
        extra = pd.DataFrame([
            {"user_id": u, "author_key": target_keys[u], "author_id": "",
             "author_name": "", "author_key_type": "target_only"}
            for u in sorted(absent_users)
        ])
        user_mapping = pd.concat([user_mapping, extra], ignore_index=True).sort_values("user_id")

    # Bütünlük denetimleri: her reply'ın ana yorumu vardır ve hiçbir ana
    # yorum yanıtsız kalmaz. Metin etiketi olmayan ana yorum bulunmaz.
    kept_roots = set(roots.comment_record_key)
    kept_parents = set(replies.parent_record_key)
    assert comments.comment_record_key.is_unique
    assert comments.comment_text.map(meaningful).all()
    assert comments.comment_record_key.isin(d.loc[good, "comment_record_key"]).all()
    assert edges.reply_record_key.is_unique
    assert kept_roots == kept_parents
    assert roots.matched_keywords.ne("").all()
    assert set(replies.parent_record_key).issubset(kept_roots)
    assert (replies.loc[replies.matched_keywords.eq(""), "yorum_kategorisi"]
            == "genel_izleyici").all()
    assert edges.source_user.ne(edges.target_user).all()
    assert set(edges.parent_record_key).issubset(kept_roots)
    assert int(weighted.weight.sum()) == len(edges)
    assert user_mapping.user_id.is_unique
    assert set(user_mapping.user_id) == set(nodes.user_id)
    assert all(
        anon_id(row.author_key) == row.user_id
        for row in user_mapping.itertuples(index=False)
    )

    comments.to_csv(output_dir / "comments.csv", index=False, encoding="utf-8-sig")
    edges.to_csv(output_dir / "edges.csv", index=False, encoding="utf-8-sig")
    weighted.to_csv(output_dir / "weighted.csv", index=False, encoding="utf-8-sig")
    nodes.to_csv(output_dir / "nodes.csv", index=False, encoding="utf-8-sig")
    user_mapping.to_csv(output_dir / "user_mapping.csv", index=False, encoding="utf-8-sig")
    stats = {
        "input_rows": original_count,
        "duplicate_rows_removed": duplicated,
        "invalid_metadata_rows_removed": int((~valid_metadata).sum()),
        "empty_or_meaningless_rows_removed": int((valid_metadata & ~text_ok).sum()),
        "non_turkish_or_uncertain_rows_removed": int((eligible & ~good).sum()),
        "removed_language_counts": {str(k): int(v) for k, v in removed_language.items()},
        "rows_after_text_language_filter": int(good.sum()),
        "turkish_dictionary_rows_kept": int((eligible & language.eq("tr_sozluk")).sum()),
        "language_neutral_name_rows_kept": int((eligible & language.eq("notr_isim")).sum()),
        "roots_without_valid_reply_removed": len(all_roots) - len(roots_with_reply),
        "replies_removed_for_missing_or_non_kpop_root": len(all_replies) - len(replies),
        "roots_with_replies_before_topic_filter": len(roots_with_reply),
        "roots_removed_for_no_kpop_keyword": len(roots_with_reply) - len(roots),
        "final_comments": len(comments),
        "final_roots": len(roots),
        "final_replies": len(replies),
        "replies_without_own_kpop_keyword": int(replies.matched_keywords.eq("").sum()),
        "replies_with_own_kpop_keyword": int(replies.matched_keywords.ne("").sum()),

        "network_edges": len(edges),
        "weighted_pairs": len(weighted),
        "unique_users": len(nodes),
        "user_mapping_rows": len(user_mapping),
        "mapping_without_original_youtube_id": int(user_mapping.author_id.eq("").sum()),
        "mapping_without_original_name": int(user_mapping.author_name.eq("").sum()),
        "roots_without_reply": 0,
        "replies_without_root": 0,
        "sentiment_classification_performed": False,
    }
    (output_dir / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--input", type=Path, default=Path("input.csv"))
    cli.add_argument("--out", type=Path, default=Path("data"))
    arguments = cli.parse_args()
    main(arguments.input, arguments.out)

