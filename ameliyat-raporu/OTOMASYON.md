# Ameliyat Raporu Asistanı — otomasyon

Uygulamanın kayıtları artifact veritabanında `cases` koleksiyonunda durur. Erişim kuralı: yalnızca artifact sahibi okur ve yazar (`{path: "", read: "owner", write: "owner"}`). Sahibin zamanlanmış görevleri `ArtifactData` aracıyla aynı koleksiyona erişir.

## Görevler

| Görev | Saat (İstanbul) | Yaptığı |
|---|---|---|
| Ameliyat klasörleri | 06:39 | Bugünün ve yarının ameliyatları için Drive klasörü açar, bağlantıyı takvim etkinliğine ekler |
| Akşam vaka hazırlığı | 21:00 | Günün her ameliyatı için vaka taslağı hazırlar (Wispr, takvim notu, Drive) ve rapor taslağı yazar; telefona bildirim |

## Otomatik taslak belgesi (`cases/<id>`)

Uygulamanın kendi rapor belgesiyle aynı alanlar, ek olarak:

- `auto`: `{at, notes: [string]}`: görevin hazırladığını ve cerrahın bakması gereken noktaları gösterir. Uygulama bu vakaları listede **oto** işaretiyle ve "Otomatik" filtresinde gösterir.
- `calEventId`: aynı etkinlik için ikinci vaka açılmaz.
- `status` her zaman `"draft"`. Görev hiçbir zaman kesinleştirmez, kesinleşmiş ya da raporu olan vakaya yazmaz, hiçbir şey silmez.

Ayarlar `cases/_settings` belgesindedir: klinik standartlar (`defaults`), rapordan çıkarılacak alanlar (`omit`), terim sözlüğü (`dict`, `dictFix`), kalıplar (`presets`).
