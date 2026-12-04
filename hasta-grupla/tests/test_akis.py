"""Uçtan uca deneme: sahte "hasta" fotoğraflarıyla tara → ozellik (basit) → eslestir → onay → aktar."""

from datetime import datetime, timedelta

import numpy as np
import pytest
from PIL import Image

from hasta_grupla.__main__ import main
from hasta_grupla.ortak import Proje

HASTA = 6


def _foto(yol, desen, saat, rng, cihaz="iPhone 15 Pro"):
    a = np.clip(desen + rng.normal(0, 12, desen.shape), 0, 255).astype(np.uint8)
    im = Image.fromarray(a).resize((300, 400), Image.NEAREST)
    exif = Image.Exif()
    exif[271], exif[272] = "Apple", cihaz
    exif.get_ifd(0x8769)[36867] = saat.strftime("%Y:%m:%d %H:%M:%S")
    im.save(yol, "JPEG", exif=exif.tobytes())


@pytest.fixture
def ornek(tmp_path):
    rng = np.random.default_rng(1)
    klasor = tmp_path / "fotolar"
    klasor.mkdir()
    gercek = {}  # dosya adı -> hasta no
    sayac = 0
    for h in range(HASTA):
        desen = rng.uniform(0, 255, (8, 6, 3))
        ameliyat = datetime(2025, 3, 1, 9) + timedelta(days=h * 2, hours=h)
        for fark in (timedelta(0), timedelta(hours=3), timedelta(days=30)):  # öncesi, sonrası, kontrol
            for k in range(4):
                sayac += 1
                ad = f"IMG_{sayac:04d}.jpg"
                _foto(klasor / ad, desen, ameliyat + fark + timedelta(seconds=40 * k), rng)
                gercek[ad] = h
    return tmp_path, klasor, gercek


def test_akis(ornek):
    kok, klasor, gercek = ornek
    calisma = str(kok / "calisma")
    main(["--calisma", calisma, "tara", str(klasor)])
    proje = Proje(calisma)
    assert len(proje.fotolar()) == HASTA * 12
    assert len(proje.oturumlar()) == HASTA * 3
    assert all(f["saat_kaynagi"] == "exif" and f["cihaz"] == "Apple iPhone 15 Pro" for f in proje.fotolar().values())

    main(["--calisma", calisma, "ozellik", "--model", "basit"])
    main(["--calisma", calisma, "eslestir"])
    gruplar = proje.gruplar()["gruplar"]
    fotolar, oturumlar = proje.fotolar(), proje.oturumlar()
    hasta_kumeleri = sorted(
        sorted({gercek[fotolar[f]["dosya"]] for o in g["oturumlar"] for f in oturumlar[o]["fotolar"]})
        for g in gruplar.values()
    )
    assert hasta_kumeleri == [[h] for h in range(HASTA)]
    assert all(len(g["oturumlar"]) == 3 for g in gruplar.values())

    # Onay ekranı işlemleri
    from hasta_grupla.onay import uygulama_olustur

    istemci = uygulama_olustur(proje).test_client()
    liste = istemci.get("/api/gruplar").get_json()
    gid = liste[0]["id"]
    detay = istemci.get(f"/api/grup/{gid}").get_json()
    assert len(detay["oturumlar"]) == 3 and detay["oneriler"]
    oid = detay["oturumlar"][0]["id"]
    ikinci_foto = detay["oturumlar"][0]["fotolar"][2]
    r = istemci.post("/api/islem", json={"tur": "bol", "oturum": oid, "foto": ikinci_foto}).get_json()
    yeni = r["yeni_grup"]
    assert len(proje.oturumlar()) == HASTA * 3 + 1
    r = istemci.post("/api/islem", json={"tur": "birlestir", "grup": gid, "kaynak": yeni})
    assert r.status_code == 200
    assert istemci.post("/api/islem", json={"tur": "onayla", "grup": gid}).status_code == 200
    assert istemci.get("/kucuk/" + ikinci_foto + ".jpg").status_code == 200
    assert istemci.get("/buyuk/" + ikinci_foto + ".jpg").status_code == 200
    assert istemci.get("/").status_code == 200

    # Yeniden eşleştirmede onaylı grup korunur
    main(["--calisma", calisma, "eslestir"])
    g2 = proje.gruplar()["gruplar"]
    assert g2[gid]["onayli"] and len(g2[gid]["oturumlar"]) == 4

    cikti = kok / "cikti"
    main(["--calisma", calisma, "aktar", str(cikti)])
    kopyalar = [p for p in cikti.rglob("*.jpg")]
    assert len(kopyalar) == HASTA * 12
    assert len(list(klasor.glob("*.jpg"))) == HASTA * 12  # orijinaller yerinde
    assert (cikti / "liste.csv").exists()
    assert sum(1 for d in cikti.iterdir() if d.is_dir() and not d.name.endswith("ONAYSIZ")) == 1
