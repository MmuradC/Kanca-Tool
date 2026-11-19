#!/usr/bin/env python3
"""Kanca 2209-A sunumu — siyah/beyaz vektor slayt ureteci.

Tek kaynak: bu betik. Cikti: slide-01..12.svg (1600x900, 16:9, saf vektor).
PDF: build.sh (rsvg-convert + pdfunite).

Not: 1600x900 px @ 96dpi = 16.667x9.375 in; PDF'e 13.333x7.5 in olarak olceklendirilir.
"""
import os
import itertools
import base64

W, H = 1600, 900
ML, MR = 96, 96
CW = W - ML - MR          # 1408
FOOT = 822                # alt cizgi
SANS = "Noto Sans, sans-serif"
MONO = "JetBrains Mono, monospace"
INK = "#000000"
PAPER = "#ffffff"

PAGE = itertools.count(1)
TOTAL = 12

def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def t(x, y, s, size=22, w=400, fam=SANS, anchor="start", ls=0, fill=INK):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{w}"{l} fill="{fill}"{a}>{esc(s)}</text>')

def mono(x, y, s, size=13, anchor="start", ls=2, fill=INK, w=400):
    return t(x, y, s, size=size, w=w, fam=MONO, anchor=anchor, ls=ls, fill=fill)

def rule(x1, y1, x2, y2=None, sw=1.4, color=INK):
    if y2 is None:
        y2 = y1
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"/>'

def box(x, y, w, h, fill="none", sw=1.6, rx=0):
    r = f' rx="{rx}"' if rx else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{r} fill="{fill}" '
            f'stroke="{INK}" stroke-width="{sw}"/>')

def arrow_h(x1, x2, y, sw=1.6):
    head = f'<path d="M{x2} {y} L{x2-11} {y-5.5} L{x2-11} {y+5.5} Z" fill="{INK}"/>'
    return f'<line x1="{x1}" y1="{y}" x2="{x2-8}" y2="{y}" stroke="{INK}" stroke-width="{sw}"/>' + head

def arrow_v(x, y1, y2, sw=1.6):
    head = f'<path d="M{x} {y2} L{x-5.5} {y2-11} L{x+5.5} {y2-11} Z" fill="{INK}"/>'
    return f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2-8}" stroke="{INK}" stroke-width="{sw}"/>' + head

def bullets(x, y, items, size=22, lh=38, mark="-"):
    out = []
    for i, it in enumerate(items):
        yy = y + i * lh
        out.append(t(x, yy, f"{mark}  {it}", size=size))
    return "".join(out)

def frame(sec):
    page = next(PAGE)
    out = []
    out.append(micro(ML, 50, "KANCA", ls=3.6))
    out.append(mono(ML + 78, 50, "·", 11, ls=0))
    out.append(micro(ML + 96, 50, sec, ls=3.2))
    out.append(mono(W - MR, 50, f"{page:02d} / {TOTAL:02d}", 11, ls=1.4, anchor="end"))
    out.append(rule(ML, 72, W - MR))
    out.append(rule(ML, FOOT, W - MR))
    out.append(mono(ML, FOOT + 30, "Muhammed Murad Chamaa  ·  TÜBİTAK 2209-A  ·  5 Kasım 2026", 11, ls=0.9))
    return "".join(out)

def doc(body, bg=PAPER):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>\n' + body + "\n</svg>\n")

def mark(x, y, s=1.0, stroke=INK, fill=None):
    """Kanca isareti. (x,y) sol-ust kose; s olcek; yerel kutu ~90x166."""
    fill = stroke if fill is None else fill
    g = []
    g.append(f'<g transform="translate({x} {y}) scale({s}) translate(-94 -24)">')
    g.append(f'<g fill="none" stroke="{stroke}" stroke-linejoin="round">')
    g.append(f'<circle cx="110" cy="40" r="13" stroke-width="6"/>')
    g.append(f'<path d="M110 53 L110 150 A34 34 0 0 0 178 150 L171 122" stroke-width="12"/>')
    g.append('</g>')
    g.append(f'<path d="M165 122 L177 123 L161 99 Z" fill="{fill}"/>')
    g.append(f'<path d="M173 115 L181 116 L170 106 Z" fill="{fill}"/>')
    g.append('</g>')
    return "".join(g)

BASE = os.path.dirname(os.path.abspath(__file__))

def image_slot(x, y, w, h, idx, label):
    """Cerceve vektor. gorsel-NN.(png|jpg) varsa icine gomulur; yoksa yer tutucu kalir."""
    for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")):
        path = os.path.join(BASE, f"gorsel-{idx:02d}.{ext}")
        if os.path.exists(path):
            data = base64.b64encode(open(path, "rb").read()).decode("ascii")
            return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
                    f'xlink:href="data:{mime};base64,{data}"/>'
                    + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    return placeholder(x, y, w, h, f"GÖRSEL {idx:02d}")

def slide_title(title, sub=None):
    s = [disp(ML, 144, title, size=46, ls=-1.5)]
    if sub:
        s.append(t(ML, 182, sub, size=20, w=400, ls=-0.1))
    return "".join(s)


def disp(x, y, s, size=46, w=700, ls=-1.4, fill=INK):
    """Display: buyuk, siki harf araligi."""
    return t(x, y, s, size=size, w=w, ls=ls, fill=fill)

def micro(x, y, s, ls=3.2, size=11, fill=INK):
    """Mikro etiket: buyuk harf, genis harf araligi."""
    return mono(x, y, s.upper(), size, ls=ls, fill=fill)

def num(x, y, s, size=56, w=800, fill=INK, anchor="start"):
    """Sayisal vurgu: mono, ExtraBold, negatif aralik."""
    return t(x, y, s, size=size, w=w, fam=MONO, ls=-2, fill=fill, anchor=anchor)

def cap(x, y, s, size=15):
    """Aciklama: italik, kucuk."""
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-style="italic" fill="{INK}">{esc(s)}</text>')

def placeholder(x, y, w, h, label="GÖRSEL"):
    """Bos vektor yer tutucu: kesikli cerceve + kose tirnaklari + etiket."""
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" '
         f'stroke-width="1.4" stroke-dasharray="8 7"/>']
    k = 18
    for cx, cy, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
        o.append(f'<path d="M{cx+dx*k} {cy} L{cx} {cy} L{cx} {cy+dy*k}" fill="none" '
                 f'stroke="{INK}" stroke-width="2.6"/>')
    o.append(mono(x + w / 2, y + h / 2 + 4, label, 11, ls=2.4, anchor="middle"))
    return "".join(o)

# ---------------------------------------------------------------- 01 kapak
def s01():
    page = next(PAGE)
    b = []
    b.append(mark(ML, 112, 1.0))
    b.append(mono(W - MR, 130, "5 KASIM 2026", 11, ls=2.6, anchor="end"))
    b.append(micro(ML, 338, "TÜBİTAK 2209-A · 2026 dönemi · lisans bitirme projesi", ls=2.6))
    b.append(disp(ML, 456, "Kanca", size=132, ls=-5))
    b.append(t(ML, 508, "Blender → Godot canlı cutscene senkronizasyonu ve ölçümlenmesi",
               size=24, ls=-0.2))
    b.append(rule(ML, 548, W - MR, sw=2))

    cols = [(96, "BAŞVURU", "11 Kasım 2026  ·  17:30"),
            (560, "KAPSAM", "3 ay  ·  İP1 + İP2"),
            (1024, "BÜTÇE", "3.000 TL")]
    for x, k, v in cols:
        b.append(micro(x, 602, k, ls=2.8))
        b.append(t(x, 642, v, size=21, w=700, ls=-0.3))

    b.append(box(ML, 690, CW, 96, fill=INK, sw=0))
    b.append(micro(ML + 28, 724, "Destek döneminin çıktısı", ls=2.6, fill=PAPER))
    b.append(t(ML + 28, 760, "Ölçüm altyapısı · üç ölçek sahne (10/100/1000 düğüm) · E1 ve E2 deneyleri",
               size=19, fill=PAPER))

    b.append(mono(ML, FOOT + 30, "Muhammed Murad Chamaa  ·  [Bölüm]  ·  Danışman: [Danışman]", 11, ls=0.9))
    b.append(mono(W - MR, 50, f"{page:02d} / {TOTAL:02d}", 11, ls=1.4, anchor="end"))
    return doc("".join(b))

# ---------------------------------------------------------------- 02 problem
def s02():
    b = [frame("PROBLEM")]
    b.append(slide_title("Her değişiklikte tam tur",
                         "Bugünkü döngü, tek bir kamera açısı değişikliği için beş adım gerektiriyor."))
    steps = [("01", ["Blender'da", "düzenleme"]),
             ("02", ["glTF dışa", "aktarma"]),
             ("03", ["Godot import", "bekleme"]),
             ("04", ["Sahneyi", "yeniden yükleme"]),
             ("05", ["Kesmeleri", "elle kurma"])]
    y, h, w, gap = 262, 104, 240, 32
    for i, (num, lines) in enumerate(steps):
        x = ML + i * (w + gap)
        b.append(box(x, y, w, h))
        b.append(mono(x + 14, y + 26, num, 12, ls=1.5))
        b.append(t(x + 14, y + 62, lines[0], size=17))
        b.append(t(x + 14, y + 86, lines[1], size=17))
        if i < len(steps) - 1:
            b.append(arrow_h(x + w + 3, x + w + gap - 3, y + h // 2))

    b.append(mono(ML, 424, "KAYIP", 12, ls=2.5))
    b.append(rule(ML, 436, W - MR))
    lost = [(96, "Kesme zamanlaması", "veri değil, elle kurulum"),
            (546, "Her turda sahne", "yeniden yükleniyor"),
            (996, "Hangi veri ne kadar", "gecikmeyle gidiyor: ölçülmemiş")]
    for x, l1, l2 in lost:
        b.append(t(x, 480, l1, size=22, w=700))
        b.append(t(x, 508, l2, size=22))

    b.append(box(ML, 596, CW, 76, fill=INK, sw=0))
    b.append(t(ML + 28, 640, "Sonuç: iterasyon süresi uzuyor, zamanlama hatası ölçülemiyor.",
               size=22, fill=PAPER))
    b.append(t(ML, 726, "Kanca bu döngüyü canlı, artımlı senkronizasyona çevirir — sahne yeniden yüklenmeden düzenlenir.",
               size=19))
    return doc("".join(b))

# ---------------------------------------------------------------- 03 kanit
def s03():
    b = [frame("BUGÜNKÜ DURUM")]
    b.append(slide_title("Prototip çalışıyor: yedi süit yeşil",
                         "Ön çalışma tamamlandı. Bu, projenin girdisidir — çıktısı değil (→ 08)."))
    stats = [(96, "24", "golden vektör", "iki dilde aynı baytlar"),
             (430, "7/7", "smoke süiti", "codec · Blender · canlı tur · Studio"),
             (764, "18", "düğümlü demo", "3 kamera · 4 kesme · 3 klip")]
    for x, big, label, sub in stats:
        b.append(box(x, 236, 300, 168, fill=INK, sw=0))
        b.append(num(x + 20, 306, big, size=62, fill=PAPER))
        b.append(mono(x + 22, 330, label, 12, ls=1.8, fill=PAPER))
        b.append(t(x + 22, 366, sub, size=14, fill=PAPER))
        b.append(t(x + 22, 388, "", size=14, fill=PAPER))

    b.append(box(1120, 236, 384, 168))
    code = ["$ ./tests/smoke.sh", "pass python-codec 54", "pass gdscript-codec 24",
            "pass live-roundtrip", "passed=7 skipped=0", "failed=0"]
    for i, line in enumerate(code):
        b.append(mono(1140, 264 + i * 24, line, 12, ls=0, fill=INK))

    b.append(mono(ML, 470, "ÖLÇÜLEN", 12, ls=2.5))
    b.append(rule(ML, 482, W - MR))
    b.append(bullets(ML, 526, [
        "Protokol iki dilde bayt düzeyinde aynı — 24 golden vektör",
        "LOD oranı 0.350: 2208 → 772 üçgen (Decimate)",
        "Canlı tur: ACK, kesme listesi, klip oynatma, zaman hizası < 40 ms",
    ], size=21, lh=40))

    b.append(mono(ML, 700, "ORTAM", 12, ls=2.5))
    b.append(rule(ML, 712, W - MR))
    b.append(mono(ML, 742, "Blender 5.2.3 LTS  ·  Godot 4.7.2  ·  Python 3.14.9  ·  i9-13900H / 31 GiB / RTX 5060",
                  13, ls=0.5))
    return doc("".join(b))

# ---------------------------------------------------------------- 03b gorseller
def s_visual():
    b = [frame("GÖRSELLER")]
    b.append(slide_title("Prototipin görünen yüzü",
                         "Üç ekran: kaynak sahne, canlı önizleme, tek pencereden yönetim."))
    slots = [(96, "01", "Blender'da demo cutscene"),
             (572, "02", "Godot canlı önizleme · HUD açık"),
             (1048, "03", "Kanca Studio · günlük ve durum")]
    for i, (x, n, label) in enumerate(slots, start=1):
        b.append(image_slot(x, 232, 440, 248, i, label))
        b.append(micro(x, 512, n, ls=2.4))
        b.append(t(x + 30, 512, label, size=16, ls=-0.2))
    b.append(rule(ML, 556, W - MR))
    b.append(mono(ML, 588, "KARE ORANI 16:9  ·  ÖNERİLEN 1600×900  ·  ÇERÇEVE VE ETİKETLER VEKTÖR KALIR",
                  11, ls=1.4))
    b.append(t(ML, 640, "Bu üç görüntü protokolün üç yüzünü kanıtlar: kaynak sahne, canlı aktarım, yönetim.",
               size=19, w=700))
    b.append(cap(ML, 672, "Ekran görüntüleri bu çerçevelere yerleştirilir; slaytın geri kalanı saf vektördür."))
    b.append(t(ML, 736, "Demo sahne prosedüreldir: 18 düğüm · 3 kamera · 4 kesme · 3 klip.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 04 cozum
def s04():
    b = [frame("ÇÖZÜM")]
    b.append(slide_title("İki yol, tek doğruluk kaynağı",
                         "Aynı sahne iki biçimde teslim edilir: hızlı iterasyon ve deterministik çıktı."))
    b.append(box(ML, 226, CW, 54, fill=INK, sw=0))
    b.append(mono(ML + 24, 259, "TEK DOĞRULUK KAYNAĞI: BLENDER SAHNESİ", 13, ls=2.2, fill=PAPER))

    panels = [(96, "CANLI YOL", ["Blender bir TCP sunucusu açar;", "Godot'taki istemci bağlanır",
                                 "Değişen veri revizyon/ACK ile", "delta olarak akar",
                                 "Klip bir kez gider, Godot'ta", "yerel oynar (TIME_SYNC 10 Hz)"]),
              (884, "BAKE YOLU", ["Headless Blender → GLB +", "cutscene.json yan dosyası",
                                  "Godot import'unda KancaBakedPlayer", "kesme listesini kurar",
                                  "Deterministik, sürümlenebilir", "teslim çıktısı"])]
    for x, label, lines in panels:
        b.append(box(x, 306, 620, 300))
        b.append(mono(x + 24, 342, label, 12, ls=2.5))
        b.append(rule(x + 24, 356, x + 596))
        for i, line in enumerate(lines):
            b.append(t(x + 24, 396 + i * 30 + (i // 2) * 14, line, size=18))

    b.append(arrow_h(724, 876, 456))

    b.append(mono(ML, 660, "TEZİN İDDİASI", 12, ls=2.5))
    b.append(rule(ML, 672, W - MR))
    b.append(t(ML, 712, "Canlı yol ile bake yolu, kesme zamanlamasında aynı sonucu verir — ve bu ölçülebilir.",
               size=24, w=700))
    b.append(t(ML, 748, "S2 kapsamında bu yakınsama, 10 koşuda kare cinsinden ölçülür (E2).", size=19))
    return doc("".join(b))

def arrow_lr(x1, x2, y, sw=1.6):
    d = 1 if x2 > x1 else -1
    head = (f'<path d="M{x2} {y} L{x2-d*11} {y-5.5} L{x2-d*11} {y+5.5} Z" fill="{INK}"/>')
    return (f'<line x1="{x1+d*8}" y1="{y}" x2="{x2-d*8}" y2="{y}" stroke="{INK}" '
            f'stroke-width="{sw}"/>') + head

# ---------------------------------------------------------------- 05 mimari
def s05():
    b = [frame("MİMARİ")]
    b.append(slide_title("Üç katman, iki uç",
                         "bpy yalnızca ana thread'de; ağ thread'leri yalnızca bayt taşır."))
    bx = [(96, "BLENDER EKLENTİSİ", ["depsgraph → kirli küme", "timer → birleştirme",
                                     "KancaServer · 2 thread", "revision / ACK tablosu",
                                     "Decimate ile LOD üretimi", "bake → GLB + sidecar"]),
          (584, "TEL PROTOKOLÜ", ["TCP · loopback", "küçük-endian ikili çerçeve",
                                  "EL sıkışma / delta / ACK", "zaman senkronu / LOD isteği",
                                  "tek şartname, iki codec", "24 golden vektör"]),
          (1072, "GODOT EKLENTİSİ", ["KancaRuntime (autoload)", "Protocol · Registry",
                                     "Applier · Director", "LodManager",
                                     "Dock · BakedPlayer", "sahne yeniden yüklenmez"])]
    for x, label, lines in bx:
        b.append(box(x, 226, 432, 336))
        b.append(mono(x + 22, 262, label, 12, ls=2))
        b.append(rule(x + 22, 276, x + 410))
        for i, line in enumerate(lines):
            b.append(t(x + 22, 316 + i * 34, line, size=17))
    b.append(arrow_lr(536, 576, 350))
    b.append(arrow_lr(1016, 1064, 350))
    b.append(arrow_lr(1064, 1016, 430))
    b.append(mono(606, 534, "→ veri    ·    ← ACK / PING / LOD isteği", 11, ls=0.6))

    b.append(box(ML, 606, CW, 96))
    b.append(mono(ML + 22, 636, "THREAD SÖZLEŞMESİ", 11, ls=2))
    b.append(mono(ML + 22, 664, "bpy → yalnızca ana thread   ·   reader/writer → yalnızca bayt   ·   control/bulk kuyrukları global sırayı korur",
                  12, ls=0))
    b.append(mono(ML + 22, 686, "bulk çerçeve, kendisinden önce kuyruğa giren NODE_UPSERT'i geçemez", 12, ls=0))

    b.append(t(ML, 760, "Bağlantı kopsa durum kaybolmaz: SCENE_RESET ile tam durum yeniden gönderilir.", size=19))
    return doc("".join(b))

# ---------------------------------------------------------------- 06 protokol
def s06():
    b = [frame("PROTOKOL")]
    b.append(slide_title("Çerçeve: 4 alan, 22 opcode",
                         "Kesme zamanlaması ve animasyon ilk kez protokolde birinci sınıf veri."))
    parts = [(96, 250, "u32", "uzunluk"), (346, 170, "u16", "opcode"),
             (516, 200, "u32", "seq"), (716, 788, "payload", "≤ 16 MB")]
    for x, w, big, small in parts:
        filled = (big == "payload")
        b.append(box(x, 236, w, 72, fill=(INK if filled else "none"), sw=(0 if filled else 1.6)))
        b.append(t(x + w / 2, 268, big, size=20, w=700, anchor="middle",
                   fill=(PAPER if filled else INK)))
        b.append(mono(x + w / 2, 290, small, 11, ls=1, anchor="middle",
                      fill=(PAPER if filled else INK)))
    b.append(mono(ML, 336, "monoton artan seq · çerçeve birleştirme (FrameDecoder.feed) · sınır denetimli Reader", 12, ls=0))

    b.append(mono(ML, 404, "OPCODE", 12, ls=2.5))
    b.append(rule(ML, 416, W - MR))
    chips = ["HELLO", "HELLO_ACK", "SCENE_RESET", "NODE_UPSERT", "TRANSFORM", "MESH_REPLACE",
             "SHOTS", "CLIP", "TIME_SYNC", "LOD_VARIANT", "ACK", "ERROR"]
    for i, c in enumerate(chips):
        col, row = i % 6, i // 6
        x = ML + col * 236
        y = 448 + row * 46
        b.append(box(x, y - 24, 210, 34, sw=1.2))
        b.append(mono(x + 12, y, c, 12, ls=0.5))

    b.append(mono(ML, 578, "ÜÇ TASARIM KARARI", 12, ls=2.5))
    b.append(rule(ML, 590, W - MR))
    cols = [(96, "DELTA", ["son gönderilen değil,", "son ACK edilen revizyon", "temel alınır"]),
            (546, "ANİMASYON", ["klip bir kez gider,", "Godot'ta yerel oynar;", "TIME_SYNC 10 Hz"]),
            (996, "LOD", ["istemci talan: piksel", "yarıçapı + hysteresis,", "varyant istek üzerine"])]
    for x, label, lines in cols:
        b.append(mono(x, 630, label, 12, ls=2))
        for i, line in enumerate(lines):
            b.append(t(x, 664 + i * 26, line, size=16))
    b.append(t(ML, 762, "Değişiklik kuralı: şema sürümü + şartname + yeni golden vektör + iki dilde yeşil test.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 07 var / yok
def s07():
    b = [frame("ÖN ÇALIŞMA / DESTEK DÖNEMİ")]
    b.append(slide_title("Bugün var olan, destek döneminin işi değildir",
                         "Geriye dönük finansman itirazının cevabı: sağdaki liste bugün depoda yok."))
    vy = 232
    b.append(box(96, vy, 684, 406))
    b.append(mono(118, vy + 34, "BUGÜN VAR — ÖN ÇALIŞMA", 12, ls=2))
    b.append(rule(118, vy + 46, 758))
    left = ["24 golden vektörlü iki dilli codec", "revizyon/ACK tabanlı delta çekirdeği",
            "Godot runtime: applier, director", "bake: GLB + cutscene.json",
            "18 düğümlü prosedürel demo", "Kanca Studio kontrol paneli"]
    for i, it in enumerate(left):
        b.append(t(118, vy + 88 + i * 52, "-", size=17))
        b.append(t(136, vy + 88 + i * 52, it, size=17))

    b.append(box(820, vy, 684, 406, fill=INK, sw=0))
    b.append(mono(842, vy + 34, "BUGÜN YOK — DESTEK DÖNEMİ", 12, ls=2, fill=PAPER))
    b.append(rule(842, vy + 46, 1482, color=PAPER))
    right = ["bench/ ölçüm dizini ve harness", "üç ölçek sahne: 10 / 100 / 1000 düğüm",
             "hiçbir ölçüm sonucu — CSV yok", "E1 ve E2 deney düzeneği",
             "30 dk soak, hata enjeksiyonu", "sürümlenmiş paket ve kullanım kılavuzu"]
    for i, it in enumerate(right):
        b.append(t(842, vy + 88 + i * 52, "-", size=17, fill=PAPER))
        b.append(t(860, vy + 88 + i * 52, it, size=17, fill=PAPER))

    b.append(mono(ML, 682, "KANIT", 12, ls=2.5))
    b.append(rule(ML, 694, W - MR))
    b.append(mono(ML, 724, "ls bench → yok   ·   bench/results → yok   ·   docs/manual.md → yok   ·   git ls-files → 1 dosya",
                  12, ls=0.3))
    b.append(t(ML, 776, "Destek, başvurudan önce bitmiş işi değil, henüz var olmayan işi finanse eder.",
               size=23, w=700))
    return doc("".join(b))

# ---------------------------------------------------------------- 08 hedefler
def s08():
    b = [frame("HEDEFLER")]
    b.append(slide_title("Üç hedef, üç ölçülebilir eşik",
                         "Eşikler sonuçlardan önce kayıt altına alındı: tutmazsa da dürüstçe raporlanır."))
    rows = [("H1", "Üç sahne boyutunda tam anlık görüntü ile delta akışını karşılaştırmak",
             "gecikme, bayt/güncelleme, birleştirilen güncelleme", "p95 ≤ 100 ms  ·  ≥ 3× bayt"),
            ("H2", "Canlı ve bake yollarının kesme zamanlamasında yakınsamasını ölçmek",
             "kesme hatası kare, poz hatası santimetre", "≤ 1 kare  ·  10/10 koşu"),
            ("H3", "Ölçüm paketini MIT ile, tek komutla yeniden üretilebilir yayımlamak",
             "harness, üç sahne üreteci, ham CSV, analiz betikleri", "tag + README + CSV")]
    for i, (tag, l1, l2, chip) in enumerate(rows):
        y = 248 + i * 150
        b.append(box(96, y, 56, 56, fill=INK, sw=0))
        b.append(t(124, y + 34, tag, size=20, w=700, anchor="middle", fill=PAPER))
        b.append(t(180, y + 28, l1, size=22, w=700))
        b.append(t(180, y + 56, l2, size=17))
        b.append(box(1048, y + 8, 456, 48, sw=1.4))
        b.append(mono(1070, y + 38, chip, 13, ls=0.8))

    b.append(mono(ML, 716, "KAPSAM DIŞI (bu dönem)", 12, ls=2.5))
    b.append(rule(ML, 728, W - MR))
    b.append(t(ML, 762, "LOD kalite ölçümü (E3) · iterasyon maliyeti (E4) · 30 dk soak · paketleme — tezde ve gelecek çalışmada raporlanır.",
               size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 09 yontem
def s09():
    b = [frame("YÖNTEM")]
    b.append(slide_title("Kontrollü ölçüm, tek makine, sabit koşullar",
                         "Tasarım bilimi: artefakt (harness) tasarımı, kontrollü ölçüm, iteratif iyileştirme."))
    b.append(box(96, 226, 660, 300))
    b.append(mono(118, 260, "DEĞİŞKENLER", 12, ls=2))
    b.append(rule(118, 272, 738))
    b.append(mono(118, 302, "BAĞIMSIZ", 11, ls=1.5))
    for i, line in enumerate(["sahne karmaşıklığı: 10 / 100 / 1000 düğüm",
                              "akış kipi: tam anlık görüntü / delta",
                              "çıktı yolu: canlı / bake"]):
        b.append(t(118, 330 + i * 28, line, size=17))
    b.append(mono(118, 428, "BAĞIMLI", 11, ls=1.5))
    for i, line in enumerate(["gecikme (p50/p95) · bayt/güncelleme",
                              "kesme hatası (kare) · poz hatası (cm)",
                              "kare süresi · birleştirilen/düşen güncelleme"]):
        b.append(t(118, 456 + i * 28, line, size=17))

    b.append(box(844, 226, 660, 300))
    b.append(mono(866, 260, "TASARIM", 12, ls=2))
    b.append(rule(866, 272, 1482))
    for i, line in enumerate(["5-10 tekrar · 2 s ısınma atılır",
                              "medyan + çeyrekler arası açıklık (IQR)",
                              "eşleştirilmiş bootstrap, %95 güven aralığı",
                              "sıcaklık günlüğü, sabit güç profili",
                              "replay: aynı koşu yeniden üretilebilir",
                              "vsync kapalı · sabit FPS · aynı makine"]):
        b.append(t(866, 306 + i * 34, line, size=17))

    ex = [(96, "E1", "karmaşıklık × akış kipi", "5 tekrar × 3 sahne × 2 kip"),
          (596, "E2", "canlı × bake kesme zamanlaması", "10 koşu, kesme sınırı karşılaştırması")]
    for x, tag, name, how in ex:
        b.append(box(x, 570, 456, 116))
        b.append(mono(x + 20, 600, tag, 13, ls=2))
        b.append(t(x + 20, 632, name, size=19, w=700))
        b.append(t(x + 20, 660, how, size=16))
    b.append(box(1092, 570, 412, 116, fill=INK, sw=0))
    b.append(mono(1112, 600, "ÖN ÇALIŞMA", 11, ls=2, fill=PAPER))
    b.append(t(1112, 632, "Prototip girdidir:", size=17, fill=PAPER))
    b.append(t(1112, 660, "ölçüm çıktıdır.", size=17, fill=PAPER))

    b.append(t(ML, 762, "Geçerlilik tehdidi açıkça yazılır: loopback, tek GPU ailesi, tek makine.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 10 takvim
def s10():
    b = [frame("TAKVİM")]
    b.append(slide_title("Üç ay, iki iş paketi, 100 puan",
                         "Kapsam kayıt penceresine göre geriye planlandı (mezuniyet: Şubat 2027)."))
    x0, mw = 96, CW / 3.0
    for i, m in enumerate(["1. AY", "2. AY", "3. AY"]):
        b.append(mono(x0 + i * mw + 8, 232, m, 11, ls=2))
    for i in range(4):
        b.append(rule(x0 + i * mw, 244, x0 + i * mw, 560, sw=0.8))

    rows = [(268, "İP1 · ölçüm altyapısı", 1, "40 puan",
             "tek komutla CSV + özet · üç sahne · replay"),
            (400, "İP2 · E1 ve E2 deneyleri", 2, "60 puan",
             "p95 ≤ 100 ms · ≥ 3× bayt · kesme hatası ≤ 1 kare")]
    for y, label, months, pts, crit in rows:
        b.append(box(x0, y, mw * months - 6, 62, fill=INK, sw=0))
        b.append(t(x0 + 18, y + 28, label, size=18, w=700, fill=PAPER))
        b.append(mono(x0 + 18, y + 50, pts, 11, ls=1.4, fill=PAPER))
        b.append(t(x0, y + 92, crit, size=15))

    b.append(mono(ML, 604, "TOPLAM", 12, ls=2.5))
    b.append(t(ML + 96, 604, "3 ay  ·  100 puan", size=18, w=700))
    b.append(rule(ML, 616, W - MR))

    b.append(mono(ML, 664, "KAPSAM DIŞI", 12, ls=2.5))
    b.append(t(ML + 120, 664, "E3 (LOD kalite) · E4 (iterasyon maliyeti) · 30 dk soak · paketleme · demo videosu",
               size=16))
    b.append(mono(ML, 704, "B PLANI", 12, ls=2.5))
    b.append(t(ML + 104, 704, "destek kararı gecikirse kapsam İP1'e iner: harness + üç sahne yine teslim edilir.",
               size=16))
    b.append(t(ML, 772, "3 aylık süre, Şubat 2027 mezuniyetiyle kayıt penceresine sığacak şekilde seçildi.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 11 riskler
def s11():
    b = [frame("RİSKLER")]
    b.append(slide_title("Her riskin yazılı bir B planı var",
                         "Ölçüm projesinde risk yönetimi, veri kaybını ve takvim kaymasını önceden kapatmaktır."))
    risks = [("Destek kararı gecikir, kayıt penceresi daralır",
              "kapsam İP1'e iner; harness + üç sahne yine teslim, E2 tez ekindeki veriyle sınırlanır"),
             ("Ölçümlerde yüksek varyans (termal, arka plan yükü)",
              "10 tekrar, medyan/IQR, sıcaklık günlüğü, sabit güç profili, termal ekipman"),
             ("Blender / Godot API değişimi",
              "sürümler sabit (5.2.3 / 4.7.2), tüm bpy erişimi tek adaptörde, günlük smoke"),
             ("1000 düğümlü sahne 8 GB VRAM'i aşar",
              "sahne 500'e düşürülür, ölçekleme eğrisi raporlanır"),
             ("Ölçüm verisi bozulur veya kaybolur",
              "replay kaydı + harici SSD'ye iki kopya (bütçe kalemi)")]
    b.append(mono(96, 250, "RİSK", 11, ls=2))
    b.append(mono(756, 250, "B PLANI", 11, ls=2))
    b.append(rule(96, 262, W - MR))
    for i, (r, plan) in enumerate(risks):
        y = 300 + i * 86
        b.append(t(96, y, r, size=18, w=700))
        b.append(t(756, y, plan, size=16))
        b.append(rule(96, y + 26, W - MR, sw=0.8))
    b.append(t(ML, 762, "Kesilmeyecek olanlar: revizyon/ACK doğruluğu ve ölçüm dürüstlüğü — bunlar B planına tabi değil.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 12 butce
def s12():
    b = [frame("BÜTÇE VE KAPANIŞ")]
    b.append(slide_title("Bütçe: 3.000 TL",
                         "Kalemler ölçüm makinesinin gerçek donanımıyla uyumlu; her kalem bir iş paketine bağlı."))
    items = [("2 TB taşınabilir SSD", "2.000", "trace / CSV arşivi ve yedekleme"),
             ("termal kararlılık ekipmanı", "700", "ölçüm varyansını azaltır"),
             ("sarf: medya, kablo, etiket", "300", "ölçüm düzeni ve arşiv")]
    b.append(mono(96, 250, "KALEM", 11, ls=2))
    b.append(mono(756, 250, "TUTAR (TL)", 11, ls=2))
    b.append(mono(916, 250, "GEREKÇE", 11, ls=2))
    b.append(rule(96, 262, 1482))
    for i, (n, p, why) in enumerate(items):
        y = 300 + i * 62
        b.append(t(96, y, n, size=18))
        b.append(mono(756, y, p, 15, ls=0))
        b.append(t(916, y, why, size=16))
        b.append(rule(96, y + 24, 1482, sw=0.8))
    b.append(box(96, 492, 780, 64, fill=INK, sw=0))
    b.append(t(118, 532, "TOPLAM", size=18, w=700, fill=PAPER))
    b.append(mono(756, 532, "3.000", 18, ls=0, anchor="end", fill=PAPER))

    b.append(box(916, 492, 566, 64))
    b.append(mono(938, 522, "ÜST SINIRIN %25'İ · doldurmak zorunlu değil", 12, ls=1.2))

    b.append(mono(96, 616, "İPTAL EDİLEN KALEMLER", 11, ls=2))
    b.append(rule(96, 628, 1482))
    b.append(t(96, 662, "bellek yükseltmesi — makinede zaten 31 GiB var", size=16))
    b.append(t(96, 694, "bulut GPU / CI — yerel RTX 5060 ölçüm için yeterli", size=16))

    b.append(rule(96, 736, 1482, sw=2))
    b.append(t(96, 782, "Kanca: ölçülebilir, yeniden üretilebilir, açık kaynak.", size=24, w=700))
    b.append(mono(1482, 782, "github.com/MmuradC/Kanca-Tool", 12, ls=0, anchor="end"))
    return doc("".join(b))

SLIDES = [s01, s02, s03, s_visual, s04, s05, s06, s07, s08, s09, s10, s11, s12]

def main():
    global PAGE, TOTAL
    out = os.path.dirname(os.path.abspath(__file__))
    TOTAL = len(SLIDES)
    PAGE = itertools.count(1)
    for i, fn in enumerate(SLIDES, start=1):
        name = f"slide-{i:02d}.svg"
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(fn())
        print("yazildi", name)
    print(f"toplam {len(SLIDES)} slayt")

if __name__ == "__main__":
    main()
