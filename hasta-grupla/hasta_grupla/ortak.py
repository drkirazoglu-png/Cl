"""Ortak yardımcılar: çalışma klasörü, dosya okuma/yazma, fotoğraf açma."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

RESIM_UZANTILARI = {".jpg", ".jpeg", ".heic", ".heif", ".png"}
KUCUK_BOYUT = 400  # onay ekranındaki küçük resimlerin uzun kenarı (piksel)

_heif_hazir = False


def heif_ac():
    """HEIC/HEIF (iPhone) dosyalarını Pillow'a tanıtır."""
    global _heif_hazir
    if not _heif_hazir:
        try:
            from pillow_heif import register_heif_opener

            register_heif_opener()
        except ImportError:
            pass
        _heif_hazir = True


def foto_id(goreli_yol: str) -> str:
    """Dosya yolundan kalıcı, kısa bir kimlik üretir (yeniden taramada aynı kalır)."""
    return hashlib.sha1(goreli_yol.replace("\\", "/").encode("utf-8")).hexdigest()[:12]


def resim_ac(yol, en_buyuk: int | None = None):
    """Fotoğrafı açar, telefonun döndürme bilgisine göre düzeltir, RGB'ye çevirir."""
    from PIL import Image, ImageOps

    heif_ac()
    im = Image.open(yol)
    if en_buyuk and im.format == "JPEG":
        im.draft("RGB", (en_buyuk, en_buyuk))
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGB":
        im = im.convert("RGB")
    if en_buyuk:
        im.thumbnail((en_buyuk, en_buyuk))
    return im


class Proje:
    """Çalışma klasöründeki tüm dosyaların yerini bilir."""

    def __init__(self, calisma="calisma"):
        self.kok = Path(calisma).resolve()
        self.kucuk = self.kok / "kucuk"
        self.ozellik = self.kok / "ozellik"
        self.ayar_dosyasi = self.kok / "proje.json"
        self.fotolar_dosyasi = self.kok / "fotolar.jsonl"
        self.oturumlar_dosyasi = self.kok / "oturumlar.json"
        self.benzerlik_dosyasi = self.kok / "benzerlik.json"
        self.gruplar_dosyasi = self.kok / "gruplar.json"

    # --- ayarlar ---------------------------------------------------------
    def ayarlar(self) -> dict:
        return json_oku(self.ayar_dosyasi, {})

    def foto_klasoru(self) -> Path:
        k = self.ayarlar().get("foto_klasoru")
        if not k:
            raise SystemExit("Önce 'tara' adımını çalıştırın (fotoğraf klasörü bilinmiyor).")
        return Path(k)

    # --- fotoğraflar -----------------------------------------------------
    def fotolar(self) -> dict[str, dict]:
        sonuc = {}
        if self.fotolar_dosyasi.exists():
            with open(self.fotolar_dosyasi, encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if satir:
                        k = json.loads(satir)
                        sonuc[k["id"]] = k
        return sonuc

    def oturumlar(self) -> dict[str, dict]:
        return json_oku(self.oturumlar_dosyasi, {"oturumlar": {}})["oturumlar"]

    def oturumlari_yaz(self, oturumlar: dict):
        json_yaz(self.oturumlar_dosyasi, {"oturumlar": oturumlar})

    def gruplar(self) -> dict:
        return json_oku(self.gruplar_dosyasi, {"gruplar": {}})

    def gruplari_yaz(self, veri: dict):
        json_yaz(self.gruplar_dosyasi, veri)


def json_oku(yol: Path, varsayilan):
    if not Path(yol).exists():
        return varsayilan
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def json_yaz(yol: Path, veri):
    """Önce geçici dosyaya yazar, sonra yerine koyar: yarıda kesilirse eski dosya bozulmaz."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(yol.suffix + ".tmp")
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
    os.replace(gecici, yol)


def saat_oku(metin: str | None) -> datetime | None:
    return datetime.fromisoformat(metin) if metin else None


def oturum_ozeti(oturum: dict, fotolar: dict) -> dict:
    """Bir oturumun başlangıç/bitiş saatini ve cihazını fotoğraflarından hesaplar."""
    saatler = sorted(fotolar[f]["saat"] for f in oturum["fotolar"] if f in fotolar and fotolar[f].get("saat"))
    cihazlar = {fotolar[f].get("cihaz") for f in oturum["fotolar"] if f in fotolar}
    return {
        "baslangic": saatler[0] if saatler else None,
        "bitis": saatler[-1] if saatler else None,
        "cihaz": ", ".join(sorted(c for c in cihazlar if c)) or "?",
        "adet": len(oturum["fotolar"]),
    }
