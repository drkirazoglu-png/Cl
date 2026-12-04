"""2. adım: Her fotoğraftan vücudun sayısal "parmak izini" çıkar.

- Kişi bölütleme (torchvision DeepLabV3): arka plan griye boyanır, vücut kırpılır.
  Böylece aynı fotoğraf odası / ameliyat masası tüm hastaları birbirine benzetmez.
- DINOv2 (Meta): kırpılmış vücuttan 1536 boyutlu bir vektör. Cilt tonu, ben, dövme,
  yara izi, vücut oranları gibi ayrıntıları yakalar.
- CLIP: fotoğrafın türü (ayakta / masada yatarken / yüz yakın çekim).

Modeller ilk çalıştırmada internetten bir kez indirilir; fotoğraflar hiçbir yere gönderilmez.
İş yarıda kesilirse kaldığı yerden devam eder.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .ortak import Proje, resim_ac

TIPLER = ["ayakta", "masada", "yuz"]
TIP_METINLERI = [
    "a medical documentation photo of a person standing",
    "a photo of a patient lying on an operating table",
    "a close-up photo of a person's face",
]
PARCA = 256  # kaç fotoğrafta bir diske kaydedilsin


def ozellikleri_yukle(proje: Proje) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Tüm parçaları okuyup {foto_id: vektör}, {foto_id: tip olasılıkları} döndürür."""
    emb, tip = {}, {}
    for p in sorted(proje.ozellik.glob("parca_*.npz")):
        with np.load(p) as d:
            for i, fid in enumerate(d["ids"]):
                emb[str(fid)] = d["emb"][i].astype(np.float32)
                tip[str(fid)] = d["tip"][i].astype(np.float32)
    return emb, tip


class Cikarici:
    """Gerçek modellerle (PyTorch) özellik çıkarır."""

    def __init__(self, boyut: int = 336, aygit: str | None = None):
        import torch
        from torchvision.models.segmentation import (
            DeepLabV3_MobileNet_V3_Large_Weights,
            deeplabv3_mobilenet_v3_large,
        )
        from transformers import AutoModel, CLIPModel, CLIPProcessor

        self.torch = torch
        self.aygit = aygit or ("cuda" if torch.cuda.is_available() else "cpu")
        self.boyut = boyut - boyut % 14  # DINOv2 yama boyutu 14
        print(f"Modeller yükleniyor ({self.aygit})...")
        self.seg = deeplabv3_mobilenet_v3_large(weights=DeepLabV3_MobileNet_V3_Large_Weights.DEFAULT)
        self.seg.eval().to(self.aygit)
        self.dino = AutoModel.from_pretrained("facebook/dinov2-base").eval().to(self.aygit)
        self.clip = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").eval().to(self.aygit)
        self.clip_isle = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        with torch.inference_mode():
            g = self.clip_isle(text=TIP_METINLERI, return_tensors="pt", padding=True).to(self.aygit)
            t = _tensore(self.clip.get_text_features(**g))
            self.tip_metin = t / t.norm(dim=-1, keepdim=True)
        self.ort = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)

    def _tensor(self, im):
        a = np.asarray(im, dtype=np.float32) / 255.0
        return (self.torch.from_numpy(a).permute(2, 0, 1) - self.ort) / self.std

    def vucut_kirp(self, im):
        """Kişiyi bulur, arka planı griye boyar, vücudun çevresinden kare kırpar."""
        from PIL import Image

        kucuk = im.copy()
        kucuk.thumbnail((520, 520))
        with self.torch.inference_mode():
            cikti = self.seg(self._tensor(kucuk).unsqueeze(0).to(self.aygit))["out"][0]
        maske = (cikti.argmax(0) == 15).cpu().numpy()  # 15 = "person"
        if maske.mean() < 0.02:  # kişi bulunamadı: tüm fotoğrafı kullan
            return _kareye_tamamla(im)
        maske_im = Image.fromarray((maske * 255).astype(np.uint8)).resize(im.size)
        from PIL import ImageFilter

        maske_im = maske_im.filter(ImageFilter.MaxFilter(9))  # kenarları biraz genişlet
        gri = Image.new("RGB", im.size, (128, 128, 128))
        vucut = Image.composite(im, gri, maske_im)
        x0, y0, x1, y1 = maske_im.getbbox()
        pay = int(0.04 * max(x1 - x0, y1 - y0))
        vucut = vucut.crop((max(0, x0 - pay), max(0, y0 - pay), min(im.width, x1 + pay), min(im.height, y1 + pay)))
        return _kareye_tamamla(vucut)

    def __call__(self, resimler: list) -> tuple[np.ndarray, np.ndarray]:
        torch = self.torch
        kirpik = [self.vucut_kirp(im).resize((self.boyut, self.boyut)) for im in resimler]
        with torch.inference_mode():
            x = torch.stack([self._tensor(k) for k in kirpik]).to(self.aygit)
            h = self.dino(pixel_values=x).last_hidden_state
            v = torch.cat([h[:, 0], h[:, 1:].mean(1)], dim=1)  # [CLS] + yamaların ortalaması
            v = v / v.norm(dim=-1, keepdim=True)
            g = self.clip_isle(images=resimler, return_tensors="pt").to(self.aygit)
            r = _tensore(self.clip.get_image_features(**g))
            r = r / r.norm(dim=-1, keepdim=True)
            tip = (100 * r @ self.tip_metin.T).softmax(-1)
        return v.cpu().numpy(), tip.cpu().numpy()


class BasitCikarici:
    """Yalnızca deneme için: model indirmeden, renk ve şekle bakan kaba bir vektör."""

    def __call__(self, resimler):
        vs = []
        for im in resimler:
            k = _kareye_tamamla(im).resize((16, 16))
            a = np.asarray(k, dtype=np.float32).ravel()
            a = a - a.mean()
            vs.append(a / (np.linalg.norm(a) + 1e-6))
        tip = np.full((len(resimler), len(TIPLER)), 1 / len(TIPLER), dtype=np.float32)
        return np.stack(vs), tip


def _tensore(c):
    """transformers sürümüne göre CLIP ya doğrudan tensör ya da çıktı nesnesi döndürür."""
    return c if hasattr(c, "norm") else c.pooler_output


def _kareye_tamamla(im):
    from PIL import Image

    kenar = max(im.size)
    kare = Image.new("RGB", (kenar, kenar), (128, 128, 128))
    kare.paste(im, ((kenar - im.width) // 2, (kenar - im.height) // 2))
    return kare


def calistir(proje: Proje, model: str = "dinov2", boyut: int = 336, parti: int = 8):
    proje.ozellik.mkdir(parents=True, exist_ok=True)
    klasor = proje.foto_klasoru()
    fotolar = proje.fotolar()
    yapilmis, _ = ozellikleri_yukle(proje)
    oturumdakiler = [f for o in proje.oturumlar().values() for f in o["fotolar"]]
    yapilacak = [f for f in oturumdakiler if f not in yapilmis and f in fotolar]
    print(f"{len(yapilmis)} fotoğraf daha önce işlenmiş, {len(yapilacak)} fotoğraf işlenecek.")
    if not yapilacak:
        return

    cikarici = BasitCikarici() if model == "basit" else Cikarici(boyut=boyut)
    parca_no = max((int(p.stem.split("_")[1]) for p in proje.ozellik.glob("parca_*.npz")), default=0)

    def ac(fid):
        try:
            return resim_ac(klasor / fotolar[fid]["dosya"], en_buyuk=1024)
        except Exception as e:
            print(f"  atlandı ({fotolar[fid]['dosya']}): {e}")
            return None

    # Fotoğrafları açmak (özellikle HEIC) yavaş: arka planda paralel açıyoruz.
    with ThreadPoolExecutor(max_workers=4) as havuz:
        for bas in range(0, len(yapilacak), PARCA):
            idler = yapilacak[bas : bas + PARCA]
            resimler = list(havuz.map(ac, idler))
            ids, embs, tips = [], [], []
            for i in range(0, len(idler), parti):
                grup = [(f, r) for f, r in zip(idler[i : i + parti], resimler[i : i + parti]) if r is not None]
                if not grup:
                    continue
                e, t = cikarici([r for _, r in grup])
                ids += [f for f, _ in grup]
                embs.append(e)
                tips.append(t)
            if ids:
                parca_no += 1
                np.savez(
                    proje.ozellik / f"parca_{parca_no:05d}.npz",
                    ids=np.array(ids),
                    emb=np.concatenate(embs).astype(np.float16),
                    tip=np.concatenate(tips).astype(np.float16),
                )
            print(f"  {min(bas + PARCA, len(yapilacak))}/{len(yapilacak)}")
    print("Tamam.")
