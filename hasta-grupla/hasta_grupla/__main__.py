"""Komut satırı: python -m hasta_grupla <adım> ...

Adımlar sırasıyla:
  tara      <foto_klasoru>   çekim saatlerini oku, küçük resim üret, oturumlara böl
  ozellik                    her fotoğraftan vücut parmak izi çıkar (uzun sürer, kaldığı yerden devam eder)
  eslestir                   oturumları benzerliğe göre hasta gruplarına ayır
  onay                       tarayıcıda onay ekranını aç
  aktar     <cikti_klasoru>  grupları klasörlere kopyala
"""

import argparse

from .ortak import Proje


def main(argv=None):
    p = argparse.ArgumentParser(prog="hasta_grupla", description="Hasta fotoğraflarını hasta bazında gruplar.")
    p.add_argument("--calisma", default="calisma", help="Ara dosyaların tutulduğu klasör (varsayılan: calisma)")
    alt = p.add_subparsers(dest="adim", required=True)

    a = alt.add_parser("tara", help="1) Fotoğrafları tara ve oturumlara böl")
    a.add_argument("klasor", help="Fotoğrafların bulunduğu klasör")
    a.add_argument("--ara", type=float, default=5, help="Bu kadar dakikadan uzun boşluk yeni oturum sayılır (varsayılan 5)")
    a.add_argument("--is", type=int, default=None, dest="is_parcacigi", help="Paralel işlem sayısı")

    a = alt.add_parser("ozellik", help="2) Vücut özelliklerini çıkar")
    a.add_argument("--model", choices=["dinov2", "basit"], default="dinov2")
    a.add_argument("--boyut", type=int, default=336, help="Model giriş çözünürlüğü (büyük = daha ayrıntılı, daha yavaş)")
    a.add_argument("--parti", type=int, default=8)

    a = alt.add_parser("eslestir", help="3) Oturumları hasta gruplarına ayır")
    a.add_argument("--esik", type=float, default=None, help="Birleştirme eşiği (boş: otomatik)")
    a.add_argument("--komsu", type=int, default=30, help="Her oturum için kaç aday karşılaştırılsın")

    a = alt.add_parser("onay", help="4) Onay ekranını aç")
    a.add_argument("--port", type=int, default=8765)
    a.add_argument("--tarayici-acma", action="store_true")

    a = alt.add_parser("aktar", help="5) Grupları klasörlere kopyala")
    a.add_argument("hedef", help="Çıktı klasörü")
    a.add_argument("--yalniz-onayli", action="store_true")

    x = p.parse_args(argv)
    proje = Proje(x.calisma)
    if x.adim == "tara":
        from . import tara

        tara.calistir(x.klasor, proje, ara_dk=x.ara, is_parcacigi=x.is_parcacigi)
    elif x.adim == "ozellik":
        from . import ozellik

        ozellik.calistir(proje, model=x.model, boyut=x.boyut, parti=x.parti)
    elif x.adim == "eslestir":
        from . import eslestir

        eslestir.calistir(proje, esik=x.esik, komsu=x.komsu)
    elif x.adim == "onay":
        from . import onay

        onay.calistir(proje, port=x.port, tarayici=not x.tarayici_acma)
    elif x.adim == "aktar":
        from . import aktar

        aktar.calistir(proje, x.hedef, yalniz_onayli=x.yalniz_onayli)


if __name__ == "__main__":
    main()
