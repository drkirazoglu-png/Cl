"""3. adım: Oturumları birbirine benzet, aynı hasta olduğu düşünülenleri grupla.

Puan: iki oturumdaki fotoğraflar tek tek karşılaştırılır; her fotoğrafın karşı oturumdaki
en iyi eşi bulunur ve en iyi birkaç eşleşmenin ortalaması alınır. Böylece "önden çekim ↔
önden çekim" gibi aynı açıdan fotoğraflar birbirini bulur; oturumlardan birinde az fotoğraf
olması puanı düşürmez.

Onaylanmış gruplara dokunulmaz: bu adım tekrar çalıştırılınca yalnızca onaysız oturumlar
yeniden gruplanır.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np

from .ortak import Proje, oturum_ozeti
from .ozellik import TIPLER, ozellikleri_yukle

EN_IYI_K = 3  # oturum puanı için kaç en iyi fotoğraf eşleşmesinin ortalaması alınır
TIP_BONUSU = 0.03  # aynı gün "ayakta" çekimden sonra "masada" çekim: masa öncesi → masa sonrası


def oturum_skoru(a: np.ndarray, b: np.ndarray, k: int = EN_IYI_K) -> float:
    s = a @ b.T
    ab = np.sort(s.max(axis=1))[::-1][:k].mean()
    ba = np.sort(s.max(axis=0))[::-1][:k].mean()
    return float((ab + ba) / 2)


def otomatik_esik(benzerlik: dict[str, list]) -> float:
    """Etiket olmadan eşik tahmini: her oturumun en iyi eşi büyük ihtimalle aynı hasta,
    10. sıradaki eşi büyük ihtimalle başka biri. İkisinin ortancalarının ortası eşik olur."""
    birinci = [l[0][1] for l in benzerlik.values() if len(l) >= 10]
    onuncu = [l[9][1] for l in benzerlik.values() if len(l) >= 10]
    if not birinci:
        return 0.75
    return float((np.median(birinci) + np.median(onuncu)) / 2)


def kumele(oturum_idleri, kenarlar, puanlar, esik) -> list[list[str]]:
    """Ortalama bağlantılı kümeleme: en güçlü eşleşmeden başlayarak birleştirir; iki grubun
    TÜM oturum çiftlerinin ortalama puanı eşiğin biraz altına düşerse birleştirmez.
    Birbirinin aday listesinde olmayan iki oturum "benzemiyor" sayılır (en düşük puan):
    böylece A~B, B~C diye birbirine hiç benzemeyen A ile C zincirleme birleşemez."""
    taban = min(puanlar.values(), default=0.0)
    kume = {o: i for i, o in enumerate(oturum_idleri)}
    uyeler = {i: [o] for i, o in enumerate(oturum_idleri)}
    for puan, a, b in sorted(kenarlar, reverse=True):
        ka, kb = kume[a], kume[b]
        if ka == kb:
            continue
        ortalama = np.mean([puanlar.get((x, y), taban) for x in uyeler[ka] for y in uyeler[kb]])
        if ortalama < esik - 0.05:
            continue
        for o in uyeler[kb]:
            kume[o] = ka
        uyeler[ka] += uyeler.pop(kb)
    return list(uyeler.values())


def calistir(proje: Proje, esik: float | None = None, komsu: int = 30):
    fotolar = proje.fotolar()
    oturumlar = proje.oturumlar()
    emb, tip = ozellikleri_yukle(proje)
    eski = proje.gruplar()

    idler, matrisler, ozet, oturum_tipi = [], [], {}, {}
    for oid, o in oturumlar.items():
        fs = [f for f in o["fotolar"] if f in emb]
        if not fs:
            continue
        idler.append(oid)
        matrisler.append(np.stack([emb[f] for f in fs]))
        ozet[oid] = oturum_ozeti(o, fotolar)
        oturum_tipi[oid] = TIPLER[int(np.stack([tip[f] for f in fs]).mean(0).argmax())]
    if len(idler) < 2:
        raise SystemExit("Eşleştirilecek yeterli oturum yok. Önce 'ozellik' adımını çalıştırın.")
    print(f"{len(idler)} oturum karşılaştırılıyor...")

    # 1) Hızlı ön eleme: oturumların ortalama vektörleriyle her oturuma en yakın adaylar.
    ort = np.stack([m.mean(0) for m in matrisler])
    ort /= np.linalg.norm(ort, axis=1, keepdims=True) + 1e-9
    komsu = min(komsu, len(idler) - 1)
    adaylar = {}
    for bas in range(0, len(idler), 1024):
        s = ort[bas : bas + 1024] @ ort.T
        for i in range(s.shape[0]):
            s[i, bas + i] = -np.inf
        en_iyi = np.argpartition(-s, komsu - 1, axis=1)[:, :komsu]
        for i, satir in enumerate(en_iyi):
            adaylar[bas + i] = satir

    # 2) Adaylar için fotoğraf fotoğraf ayrıntılı puan.
    puanlar: dict[tuple[str, str], float] = {}
    for i, js in adaylar.items():
        for j in js:
            a, b = idler[i], idler[int(j)]
            if (a, b) in puanlar:
                continue
            p = oturum_skoru(matrisler[i], matrisler[int(j)]) + _tip_bonusu(a, b, ozet, oturum_tipi)
            puanlar[(a, b)] = puanlar[(b, a)] = p

    benzerlik: dict[str, list] = {o: [] for o in idler}
    for (a, b), p in puanlar.items():
        benzerlik[a].append([b, round(p, 4)])
    for liste in benzerlik.values():
        liste.sort(key=lambda x: -x[1])

    if esik is None:
        esik = otomatik_esik(benzerlik)
        print(f"Otomatik eşik: {esik:.3f}")

    # Karşılıklı en iyi eş olanlar biraz daha düşük puanla da bağlanabilir.
    en_iyi_es = {o: l[0][0] for o, l in benzerlik.items() if l}
    kenarlar = []
    for (a, b), p in puanlar.items():
        if a < b and (p >= esik or (en_iyi_es.get(a) == b and en_iyi_es.get(b) == a and p >= esik - 0.05)):
            kenarlar.append((p, a, b))

    # 3) Onaylı gruplar sabit kalır, kalan oturumlar kümelenir.
    onayli = {g: v for g, v in eski["gruplar"].items() if v.get("onayli")}
    kilitli = {o for v in onayli.values() for o in v["oturumlar"]}
    serbest = [o for o in idler if o not in kilitli]
    kenarlar = [k for k in kenarlar if k[1] not in kilitli and k[2] not in kilitli]
    kumeler = kumele(serbest, kenarlar, puanlar, esik)
    # Özellik çıkarılamayan oturumlar da tek başına grup olarak görünsün.
    eksik = [o for o in oturumlar if o not in ozet and o not in kilitli]
    kumeler += [[o] for o in eksik]

    gruplar = dict(onayli)
    sira = max((int(g[1:]) for g in gruplar), default=0)
    for k in sorted(kumeler, key=lambda k: min(ozet.get(o, {}).get("baslangic") or "" for o in k)):
        sira += 1
        gruplar[f"G{sira:05d}"] = {"oturumlar": sorted(k, key=lambda o: ozet.get(o, {}).get("baslangic") or ""), "onayli": False}

    proje.gruplari_yaz({"gruplar": gruplar, "esik": esik, "oturum_tipi": oturum_tipi})
    from .ortak import json_yaz

    json_yaz(proje.benzerlik_dosyasi, benzerlik)

    boyutlar = [len(v["oturumlar"]) for v in gruplar.values()]
    print(
        f"Tamam. {len(gruplar)} grup (tahmini hasta): "
        f"{sum(b == 1 for b in boyutlar)} tek oturumlu, {sum(b > 1 for b in boyutlar)} çok oturumlu, "
        f"{len(onayli)} onaylı."
    )


def _tip_bonusu(a, b, ozet, oturum_tipi) -> float:
    ta, tb = oturum_tipi[a], oturum_tipi[b]
    if {ta, tb} != {"ayakta", "masada"}:
        return 0.0
    ayakta, masada = (a, b) if ta == "ayakta" else (b, a)
    t1, t2 = ozet[ayakta]["bitis"], ozet[masada]["baslangic"]
    if not t1 or not t2:
        return 0.0
    fark = (datetime.fromisoformat(t2) - datetime.fromisoformat(t1)).total_seconds() / 3600
    return TIP_BONUSU if 0 < fark <= 12 else 0.0
