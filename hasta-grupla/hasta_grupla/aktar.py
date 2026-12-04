"""5. adım: Grupları klasörlere kopyala. Orijinal fotoğraflara asla dokunulmaz (taşınmaz, silinmez).

cikti/
  Hasta_00001/
    2025-03-14_10-42_ayakta/   IMG_1234.HEIC ...
    2025-03-14_14-05_masada/   ...
  Hasta_00002_ONAYSIZ/         (onay ekranında henüz onaylanmamış)
  liste.csv                    her fotoğrafın hangi hastaya / oturuma gittiği
"""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

from .ortak import Proje, oturum_ozeti


def calistir(proje: Proje, hedef: str, yalniz_onayli: bool = False):
    hedef = Path(hedef).resolve()
    kaynak = proje.foto_klasoru()
    if hedef == kaynak or kaynak in hedef.parents:
        raise SystemExit("Çıktı klasörü, fotoğrafların bulunduğu klasörün içinde olmamalı.")
    fotolar = proje.fotolar()
    oturumlar = proje.oturumlar()
    gveri = proje.gruplar()
    tipler = gveri.get("oturum_tipi", {})
    hedef.mkdir(parents=True, exist_ok=True)

    satirlar, kopyalanan = [], 0
    sirali = sorted(gveri["gruplar"].items())
    for no, (gid, g) in enumerate(sirali, 1):
        if yalniz_onayli and not g.get("onayli"):
            continue
        hasta = f"Hasta_{no:05d}" + ("" if g.get("onayli") else "_ONAYSIZ")
        for oid in g["oturumlar"]:
            if oid not in oturumlar:
                continue
            ozet = oturum_ozeti(oturumlar[oid], fotolar)
            zaman = (ozet["baslangic"] or "tarihsiz")[:16].replace("T", "_").replace(":", "-")
            klasor = hedef / hasta / f"{zaman}_{tipler.get(oid, 'oturum')}"
            klasor.mkdir(parents=True, exist_ok=True)
            for fid in oturumlar[oid]["fotolar"]:
                f = fotolar[fid]
                kaynak_dosya = kaynak / f["dosya"]
                hedef_dosya = klasor / Path(f["dosya"]).name
                if hedef_dosya.exists() and hedef_dosya.stat().st_size != kaynak_dosya.stat().st_size:
                    hedef_dosya = klasor / f"{fid}_{Path(f['dosya']).name}"
                if not hedef_dosya.exists():
                    shutil.copy2(kaynak_dosya, hedef_dosya)
                    kopyalanan += 1
                satirlar.append([hasta, gid, oid, f.get("saat", ""), f["dosya"], str(hedef_dosya.relative_to(hedef))])

    with open(hedef / "liste.csv", "w", newline="", encoding="utf-8-sig") as c:  # Excel Türkçe karakterleri doğru açsın
        w = csv.writer(c, delimiter=";")
        w.writerow(["hasta", "grup", "oturum", "cekim_saati", "orijinal_dosya", "yeni_konum"])
        w.writerows(satirlar)
    print(f"Tamam. {kopyalanan} fotoğraf kopyalandı → {hedef}")
    print(f"Liste: {hedef / 'liste.csv'}")
