"""4. adım: Tarayıcıda açılan onay ekranı (yalnızca bu bilgisayarda çalışır, internete açılmaz).

Her grup = sistemin "bu oturumlar aynı hasta" tahmini. Ekranda:
  - grubu onaylama,
  - bir oturumu gruptan çıkarma ya da başka gruba taşıma,
  - önerilen benzer bir grupla birleştirme,
  - içinde iki hasta karışmış bir oturumu bir fotoğraftan itibaren bölme
yapılır. Her işlem anında gruplar.json / oturumlar.json dosyalarına kaydedilir.
"""

from __future__ import annotations

import io
import threading
import webbrowser
from pathlib import Path

from .ortak import Proje, json_oku, oturum_ozeti, resim_ac

KILIT = threading.Lock()


def uygulama_olustur(proje: Proje):
    from flask import Flask, abort, jsonify, request, send_file, send_from_directory

    app = Flask(__name__, static_folder=None)
    fotolar = proje.fotolar()
    foto_klasoru = proje.foto_klasoru()

    def yukle():
        return proje.gruplar(), proje.oturumlar(), json_oku(proje.benzerlik_dosyasi, {})

    def oturum_bilgisi(oid, oturumlar, gveri):
        o = oturumlar[oid]
        ozet = oturum_ozeti(o, fotolar)
        ozet.update(id=oid, fotolar=o["fotolar"], tip=gveri.get("oturum_tipi", {}).get(oid, "?"))
        return ozet

    def grup_bul(gveri, oid):
        for gid, g in gveri["gruplar"].items():
            if oid in g["oturumlar"]:
                return gid
        return None

    def yeni_grup_id(gveri):
        return f"G{max((int(g[1:]) for g in gveri['gruplar']), default=0) + 1:05d}"

    @app.get("/")
    def ana_sayfa():
        return send_from_directory(Path(__file__).parent / "arayuz", "onay.html")

    @app.get("/kucuk/<fid>.jpg")
    def kucuk(fid):
        return send_from_directory(proje.kucuk, f"{fid}.jpg", max_age=86400)

    @app.get("/buyuk/<fid>.jpg")
    def buyuk(fid):
        if fid not in fotolar:
            abort(404)
        im = resim_ac(foto_klasoru / fotolar[fid]["dosya"], en_buyuk=1600)
        tampon = io.BytesIO()
        im.save(tampon, "JPEG", quality=88)
        tampon.seek(0)
        return send_file(tampon, mimetype="image/jpeg")

    @app.get("/api/gruplar")
    def gruplar():
        gveri, oturumlar, _ = yukle()
        liste = []
        for gid, g in gveri["gruplar"].items():
            ozetler = [oturum_ozeti(oturumlar[o], fotolar) for o in g["oturumlar"] if o in oturumlar]
            if not ozetler:
                continue
            ilk = g["oturumlar"][0]
            liste.append(
                {
                    "id": gid,
                    "onayli": g.get("onayli", False),
                    "oturum": len(ozetler),
                    "foto": sum(o["adet"] for o in ozetler),
                    "ilk_tarih": min((o["baslangic"] or "") for o in ozetler),
                    "son_tarih": max((o["bitis"] or "") for o in ozetler),
                    "kapak": oturumlar[ilk]["fotolar"][0] if ilk in oturumlar else None,
                }
            )
        return jsonify(liste)

    @app.get("/api/grup/<gid>")
    def grup(gid):
        gveri, oturumlar, benzerlik = yukle()
        g = gveri["gruplar"].get(gid)
        if not g:
            abort(404)
        bilgiler = [oturum_bilgisi(o, oturumlar, gveri) for o in g["oturumlar"] if o in oturumlar]
        # Öneriler: bu gruptaki oturumlara en çok benzeyen başka gruplar.
        oneriler: dict[str, float] = {}
        for oid in g["oturumlar"]:
            for diger, puan in benzerlik.get(oid, [])[:15]:
                dg = grup_bul(gveri, diger)
                if dg and dg != gid:
                    oneriler[dg] = max(oneriler.get(dg, -1), puan)
        en_iyi = sorted(oneriler.items(), key=lambda x: -x[1])[:6]
        oneri_listesi = []
        for dg, puan in en_iyi:
            og = gveri["gruplar"][dg]
            oneri_listesi.append(
                {
                    "id": dg,
                    "puan": round(puan, 3),
                    "onayli": og.get("onayli", False),
                    "oturumlar": [oturum_bilgisi(o, oturumlar, gveri) for o in og["oturumlar"] if o in oturumlar],
                }
            )
        return jsonify(
            {"id": gid, "onayli": g.get("onayli", False), "oturumlar": bilgiler, "oneriler": oneri_listesi, "esik": gveri.get("esik")}
        )

    @app.post("/api/islem")
    def islem():
        v = request.get_json(force=True)
        tur = v.get("tur")
        with KILIT:
            gveri, oturumlar, _ = yukle()
            G = gveri["gruplar"]
            sonuc = {}
            if tur in ("onayla", "onay_kaldir"):
                G[v["grup"]]["onayli"] = tur == "onayla"
            elif tur == "ayir":  # oturumu gruptan çıkarıp tek başına yeni gruba koy
                eski = grup_bul(gveri, v["oturum"])
                G[eski]["oturumlar"].remove(v["oturum"])
                yeni = yeni_grup_id(gveri)
                G[yeni] = {"oturumlar": [v["oturum"]], "onayli": False}
                sonuc["yeni_grup"] = yeni
            elif tur == "tasi":  # oturumu başka bir gruba taşı
                hedef = v["hedef"].strip().upper()
                if not hedef.startswith("G"):
                    hedef = f"G{int(hedef):05d}"
                if hedef not in G:
                    return jsonify({"hata": f"{hedef} diye bir grup yok"}), 400
                eski = grup_bul(gveri, v["oturum"])
                G[eski]["oturumlar"].remove(v["oturum"])
                G[hedef]["oturumlar"].append(v["oturum"])
                G[hedef]["onayli"] = False
                sonuc["hedef"] = hedef
            elif tur == "birlestir":  # diğer grubun tüm oturumlarını bu gruba al
                kaynak, hedef = v["kaynak"], v["grup"]
                G[hedef]["oturumlar"] += G[kaynak]["oturumlar"]
                G[hedef]["onayli"] = False
                del G[kaynak]
            elif tur == "bol":  # oturumu verilen fotoğraftan itibaren ikiye böl
                oid, fid = v["oturum"], v["foto"]
                fs = oturumlar[oid]["fotolar"]
                i = fs.index(fid)
                if i == 0:
                    return jsonify({"hata": "İlk fotoğraftan bölünemez"}), 400
                yeni_o = f"O{max(int(o[1:]) for o in oturumlar) + 1:05d}"
                oturumlar[oid]["fotolar"], oturumlar[yeni_o] = fs[:i], {"fotolar": fs[i:]}
                yeni = yeni_grup_id(gveri)
                G[yeni] = {"oturumlar": [yeni_o], "onayli": False}
                gveri.setdefault("oturum_tipi", {})[yeni_o] = gveri.get("oturum_tipi", {}).get(oid, "?")
                proje.oturumlari_yaz(oturumlar)
                sonuc["yeni_grup"] = yeni
            else:
                return jsonify({"hata": "bilinmeyen işlem"}), 400
            # Boş kalan grupları temizle, oturumları zamana göre sırala.
            for gid in [g for g, x in G.items() if not x["oturumlar"]]:
                del G[gid]
            for x in G.values():
                x["oturumlar"].sort(key=lambda o: oturum_ozeti(oturumlar[o], fotolar)["baslangic"] or "")
            proje.gruplari_yaz(gveri)
        return jsonify({"tamam": True, **sonuc})

    return app


def calistir(proje: Proje, port: int = 8765, tarayici: bool = True):
    if not proje.gruplar_dosyasi.exists():
        raise SystemExit("Önce 'eslestir' adımını çalıştırın.")
    app = uygulama_olustur(proje)
    adres = f"http://127.0.0.1:{port}"
    print(f"Onay ekranı: {adres}  (kapatmak için bu pencerede Ctrl+C)")
    if tarayici:
        threading.Timer(1.0, lambda: webbrowser.open(adres)).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
