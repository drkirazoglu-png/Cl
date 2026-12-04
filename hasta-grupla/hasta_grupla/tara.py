"""1. adım: Fotoğrafları tara, çekim saatlerini oku, küçük resim üret, oturumlara böl.

Oturum = aynı cihazla, aralarında `ara_dk` dakikadan uzun boşluk olmadan çekilmiş fotoğraflar.
Bir oturumdaki fotoğrafların hepsinin aynı hastaya ait olduğu varsayılır
(yanlışsa onay ekranında "oturumu buradan böl" ile düzeltilir).
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from .ortak import KUCUK_BOYUT, RESIM_UZANTILARI, Proje, foto_id, heif_ac, json_yaz

EXIF_IFD = 0x8769
TAG_CEKIM = 36867  # DateTimeOriginal
TAG_SAYISALLASTIRMA = 36868  # DateTimeDigitized
TAG_SUBSEC = {36867: 37521, 36868: 37522}
TAG_TARIH = 306  # DateTime
TAG_MARKA, TAG_MODEL = 271, 272


def _exif_tarih(deger, subsec=None) -> datetime | None:
    if not deger:
        return None
    try:
        t = datetime.strptime(str(deger).strip()[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    if subsec:
        rakam = "".join(c for c in str(subsec) if c.isdigit())[:6]
        if rakam:
            t = t.replace(microsecond=int(rakam.ljust(6, "0")))
    return t


def exif_bilgisi(im) -> tuple[datetime | None, str, str | None]:
    """(çekim saati, saatin kaynağı, cihaz) döndürür."""
    exif = im.getexif()
    ifd = exif.get_ifd(EXIF_IFD) if exif else {}
    saat, kaynak = None, "yok"
    for tag in (TAG_CEKIM, TAG_SAYISALLASTIRMA):
        saat = _exif_tarih(ifd.get(tag), ifd.get(TAG_SUBSEC[tag]))
        if saat:
            kaynak = "exif"
            break
    if not saat:
        saat = _exif_tarih(exif.get(TAG_TARIH)) if exif else None
        if saat:
            kaynak = "exif-tarih"
    marka = str(exif.get(TAG_MARKA, "") or "").strip("\x00 ") if exif else ""
    model = str(exif.get(TAG_MODEL, "") or "").strip("\x00 ") if exif else ""
    cihaz = model if model.lower().startswith(marka.lower()) else f"{marka} {model}".strip()
    return saat, kaynak, cihaz or None


def _isle(arg) -> dict:
    """Tek fotoğrafı işler (ayrı süreçte çalışır)."""
    from PIL import Image, ImageOps

    tam_yol, goreli, kucuk_klasor = arg
    heif_ac()
    fid = foto_id(goreli)
    kayit = {"id": fid, "dosya": goreli}
    try:
        with Image.open(tam_yol) as im:
            saat, kaynak, cihaz = exif_bilgisi(im)
            if im.format == "JPEG":
                im.draft("RGB", (KUCUK_BOYUT * 2, KUCUK_BOYUT * 2))
            im = ImageOps.exif_transpose(im)
            kayit["genislik"], kayit["yukseklik"] = im.size
            im = im.convert("RGB")
            im.thumbnail((KUCUK_BOYUT, KUCUK_BOYUT))
            im.save(Path(kucuk_klasor) / f"{fid}.jpg", "JPEG", quality=82)
        if not saat:
            saat, kaynak = datetime.fromtimestamp(os.path.getmtime(tam_yol)), "dosya-tarihi"
        kayit.update(saat=saat.isoformat(), saat_kaynagi=kaynak, cihaz=cihaz)
    except Exception as e:  # bozuk / okunamayan dosya: kaydet, atla
        kayit["hata"] = f"{type(e).__name__}: {e}"
    return kayit


def dosyalari_bul(klasor: Path) -> list[str]:
    bulunan = []
    for kok, _, dosyalar in os.walk(klasor):
        for d in dosyalar:
            if d.startswith("._"):  # Mac'in gizli yan dosyaları
                continue
            if Path(d).suffix.lower() in RESIM_UZANTILARI:
                bulunan.append(os.path.relpath(os.path.join(kok, d), klasor))
    return sorted(bulunan)


def oturumlara_bol(fotolar: list[dict], ara_dk: float) -> list[list[str]]:
    """Fotoğrafları cihaz cihaz zamana göre sıralar, uzun boşluklarda yeni oturum açar."""
    cihaza_gore: dict[str, list[dict]] = {}
    for f in fotolar:
        cihaza_gore.setdefault(f.get("cihaz") or "?", []).append(f)
    ara = timedelta(minutes=ara_dk)
    oturumlar = []
    for liste in cihaza_gore.values():
        liste.sort(key=lambda f: (f["saat"], f["dosya"]))
        simdiki, onceki = [], None
        for f in liste:
            t = datetime.fromisoformat(f["saat"])
            if onceki is not None and t - onceki > ara:
                oturumlar.append(simdiki)
                simdiki = []
            simdiki.append(f["id"])
            onceki = t
        if simdiki:
            oturumlar.append(simdiki)
    return oturumlar


def calistir(foto_klasoru: str, proje: Proje, ara_dk: float = 5, is_parcacigi: int | None = None):
    klasor = Path(foto_klasoru).resolve()
    if not klasor.is_dir():
        raise SystemExit(f"Klasör bulunamadı: {klasor}")
    proje.kok.mkdir(parents=True, exist_ok=True)
    proje.kucuk.mkdir(exist_ok=True)
    ayar = proje.ayarlar()
    ayar.update(foto_klasoru=str(klasor), ara_dk=ara_dk)
    json_yaz(proje.ayar_dosyasi, ayar)

    print(f"Klasör taranıyor: {klasor}")
    goreli_yollar = dosyalari_bul(klasor)
    onceki = proje.fotolar()
    yapilacak = [g for g in goreli_yollar if foto_id(g) not in onceki or "hata" in onceki[foto_id(g)]]
    print(f"{len(goreli_yollar)} fotoğraf bulundu, {len(yapilacak)} tanesi işlenecek.")

    if yapilacak:
        # Hatalı kayıtları yeniden deneyeceğimiz için dosyayı temizden yazıyoruz.
        saglam = [k for k in onceki.values() if "hata" not in k]
        with open(proje.fotolar_dosyasi, "w", encoding="utf-8") as f:
            for k in saglam:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        isler = [(str(klasor / g), g, str(proje.kucuk)) for g in yapilacak]
        with ProcessPoolExecutor(max_workers=is_parcacigi) as havuz, open(
            proje.fotolar_dosyasi, "a", encoding="utf-8"
        ) as cikti:
            for i, kayit in enumerate(havuz.map(_isle, isler, chunksize=16), 1):
                cikti.write(json.dumps(kayit, ensure_ascii=False) + "\n")
                if i % 500 == 0 or i == len(isler):
                    cikti.flush()
                    print(f"  {i}/{len(isler)}")

    fotolar = proje.fotolar()
    hatali = [k for k in fotolar.values() if "hata" in k]
    saatsiz = [k for k in fotolar.values() if k.get("saat_kaynagi") == "dosya-tarihi"]

    # Önceki oturumlar (ve onay ekranında yapılan bölmeler) korunur; yalnız yeni fotoğraflar eklenir.
    oturumlar = proje.oturumlar()
    oturumdakiler = {f for o in oturumlar.values() for f in o["fotolar"]}
    yeniler = [k for k in fotolar.values() if "hata" not in k and k["id"] not in oturumdakiler]
    sira = max((int(o[1:]) for o in oturumlar), default=0)
    for liste in oturumlara_bol(yeniler, ara_dk):
        sira += 1
        oturumlar[f"O{sira:05d}"] = {"fotolar": liste}
    proje.oturumlari_yaz(oturumlar)

    print()
    print(f"Tamam. {len(fotolar) - len(hatali)} fotoğraf, {len(oturumlar)} oturum.")
    if hatali:
        print(f"UYARI: {len(hatali)} fotoğraf açılamadı (fotolar.jsonl içinde 'hata' alanına bakın).")
    if saatsiz:
        print(
            f"UYARI: {len(saatsiz)} fotoğrafta çekim saati yok, dosya tarihi kullanıldı. "
            "Bunlar orijinal değilse oturumları yanlış olabilir."
        )
