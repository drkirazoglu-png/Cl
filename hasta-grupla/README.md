# Hasta Gruplama

Binlerce hasta fotoğrafını (masa öncesi, masa sonrası, ayakta kontrol) **hasta bazında** gruplar.
Yüz görünmese de çalışır: çekim saatleri ve vücut benzerliğiyle grupları tahmin eder, son kararı siz verirsiniz.

**Gizlilik:** Her şey sizin bilgisayarınızda çalışır. Fotoğraflar hiçbir yere yüklenmez.
İnternet yalnızca kurulumda ve ilk çalıştırmada modelleri bir kez indirmek için gerekir.
Orijinal fotoğraflara dokunulmaz: hiçbiri taşınmaz, silinmez ya da değiştirilmez.

## Nasıl çalışır?

1. **Tara.** Her fotoğrafın çekim saatini okur. Aynı telefonla, aralarında 5 dakikadan uzun boşluk
   olmadan çekilen fotoğrafları bir **oturum** sayar (bir oturum = bir hasta, bir çekim).
   40.000 fotoğraf birkaç bin oturuma iner.
2. **Özellik çıkar.** Her fotoğrafta kişiyi bulur ve arka planı siler. Böylece aynı oda ya da masa
   herkesi birbirine benzetmez. Sonra vücuttan sayısal bir "parmak izi" çıkarır: cilt tonu, ben,
   dövme, yara izi, vücut oranları. Fotoğrafın türünü de tahmin eder: ayakta, masada ya da yüz.
3. **Grupla.** Oturumları birbirine benzetir ve aynı hasta olduğu düşünülenleri tek grupta toplar.
   Aynı gün önce ayakta, saatler sonra masada çekilen oturumlara (masa öncesi → masa sonrası) küçük bir ek puan verir.
4. **Onay ekranı.** Tarayıcıda her grubu tek tek görürsünüz. Doğruysa **Enter**'a basarsınız.
   Yanlışsa oturumu gruptan çıkarır, başka gruba taşır ya da önerilen benzer grupla birleştirirsiniz.
5. **Kopyala.** Grupları `Hasta_00001/2025-03-14_10-42_ayakta/...` düzeninde klasörlere kopyalar
   ve bir `liste.csv` (Excel) dosyası çıkarır.

## 1. Fotoğrafları Mac'ten Windows'a aktarma

Çekim saati, fotoğrafın içindeki EXIF bilgisinden okunur. Bu bilgiyi korumak çok önemli:

- Fotoğraflar Mac'te **bir klasördeyse**: klasörü harici disk ya da USB bellekle olduğu gibi kopyalayın.
- Fotoğraflar Mac'in **Fotoğraflar (Photos) uygulamasındaysa**: hepsini seçin →
  *Dosya → Dışa Aktar → Değiştirilmemiş Orijinali Dışa Aktar*. "Dışa Aktar … Fotoğraf" seçeneğini kullanmayın.
- **WhatsApp, e-posta ya da AirDrop dönüştürmesi kullanmayın.** Bunlar çekim saatini silebilir.

HEIC (iPhone) dosyaları sorunsuz okunur, dönüştürmeye gerek yok.
Diskte 40.000 fotoğrafın kendisinden başka küçük resimler için yaklaşık **2 GB** boş yer gerekir.

## 2. Kurulum (bir kez)

1. [python.org](https://www.python.org/downloads/) adresinden **Python 3.12**'yi kurun.
   Kurulumun ilk ekranında **"Add python.exe to PATH"** kutusunu işaretleyin.
2. Bu `hasta-grupla` klasöründeki **`kurulum.bat`** dosyasına çift tıklayın (5–10 dakika sürer).

> **NVIDIA ekran kartınız varsa** 2. adım çok hızlanır. Kurulumdan sonra
> [pytorch.org](https://pytorch.org/get-started/locally/) sayfasında Windows + Pip + CUDA seçin ve gösterilen
> komutu `.venv\Scripts\activate` yaptıktan sonra çalıştırın.

## 3. Kullanım

**`calistir.bat`** dosyasına çift tıklayın. Açılan menüden adımları sırasıyla seçin:

| Adım | Ne yapar | 40 bin fotoğrafta tahmini süre |
|---|---|---|
| 1) Tara | Fotoğraf klasörünü pencereye sürükleyip bırakın | 15–40 dk |
| 2) Özellik çıkar | İlk seferde modelleri indirir (~1 GB) | Ekran kartsız 6–12 saat, NVIDIA kartla ~1 saat |
| 3) Grupla | | 1–5 dk |
| 4) Onay ekranı | Tarayıcıda açılır | Sizin hızınıza bağlı |
| 5) Kopyala | Çıktı için **boş** bir klasör seçin | 10–30 dk |

2. adım uzun sürer. Gece çalışmaya bırakabilirsiniz. Bilgisayar kapanırsa aynı adımı tekrar seçin,
kaldığı yerden devam eder.

### Onay ekranında

- **Kontrol bekleyen** sekmesi: sistemin birden fazla oturumu aynı hasta saydığı gruplar.
  Önce bunları kontrol edin.
- **Enter**: grubu onayla ve sıradakine geç. **↑ / ↓**: gruplar arasında gezin.
- Fotoğrafa tıklayın: büyük açılır (ben, dövme, yara izi gibi ayrıntıları kontrol etmek için).
- **Gruptan çıkar**: o oturum bu hastaya ait değilse.
- **Taşı…**: oturumu bildiğiniz başka bir grup numarasına taşır.
- **Bu gruba ekle**: aşağıdaki önerilerden biri de aynı hastaysa birleştirir.
- **✂ buradan böl**: fotoğrafın üzerine gelince çıkar. Bir oturumda iki hasta art arda çekilmişse
  ikinci hastanın ilk fotoğrafından bölün.
- **Tek oturumlu** sekmesi: eşi bulunamayan oturumlar. Önerilere bakarak doğru gruba ekleyin.

Her işlem anında kaydedilir. Ekranı kapatıp sonra devam edebilirsiniz.
**3) Grupla** adımını tekrar çalıştırırsanız onayladığınız gruplar olduğu gibi kalır,
yalnızca onaysızlar yeniden gruplanır.

## Ayar ipuçları

Komut satırından çalıştırırken (`.venv\Scripts\activate` sonrası):

- `python -m hasta_grupla tara KLASOR --ara 3`: oturumları ayıran boşluk süresi, dakika cinsinden
  (varsayılan 5). Ardışık hastalar aynı oturuma karışıyorsa düşürün. Bir hastanın çekimi
  bölünüyorsa artırın. Bu ayar yalnız henüz oturuma girmemiş fotoğraflar için geçerlidir. Baştan almak
  için `calisma\oturumlar.json` ve `calisma\gruplar.json` dosyalarını silin.
- `python -m hasta_grupla eslestir --esik 0.70`: birleştirme eşiği. Boş bırakılırsa otomatik hesaplanır
  ve ekrana yazılır. Gruplarda farklı hastalar karışıyorsa artırın. Aynı hasta çok parçaya bölünüyorsa düşürün.
- `python -m hasta_grupla ozellik --boyut 448`: daha ayrıntılı (ben, dövme) ama daha yavaş.
  Değiştirirseniz `calisma\ozellik` klasörünü silip yeniden çalıştırın.

## Önerilen ilk deneme

Önce 40 bin fotoğrafın tamamıyla başlamayın. **Hastalarını bildiğiniz 300–500 fotoğrafı** ayrı bir klasöre
kopyalayıp tüm adımları onunla deneyin ve sonuçların ne kadar doğru çıktığına bakın.
Gerekirse eşik ve oturum aralığı ayarlarını burada belirleyin.

## Dosyalar

```
hasta_grupla/
  tara.py       1) EXIF çekim saati, küçük resimler, oturumlar
  ozellik.py    2) Kişi bölütleme (DeepLabV3) + DINOv2 vücut vektörü + CLIP fotoğraf türü
  eslestir.py   3) Oturum benzerliği ve kısıtlı kümeleme
  onay.py       4) Yerel onay ekranı (Flask, yalnızca 127.0.0.1)
  aktar.py      5) Klasörlere kopyalama + liste.csv
calisma/        ara dosyalar (otomatik oluşur; hasta verisi içerir, paylaşmayın)
```

Geliştirici testi: `pip install pytest && python -m pytest -q tests`
