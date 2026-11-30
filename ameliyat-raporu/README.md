# Ameliyat Raporu Asistanı

claude.ai artifact olarak çalışan, plastik/estetik cerrahi ameliyat raporu ve taburculuk epikrizi taslağı hazırlayan tek sayfalık uygulama.

- `index.html`: yayımlanan artifact'in kaynağı. Çalışma zamanı yetenekleri: `sample` (Claude), `db` (kişiye özel kayıt), `user`, `downloads`.
- Şablonlar, rapor iskeleti ve cerrah tercihleri sayfanın içindeki `<script id="kb">` bloğundadır.
- Hasta verisi bu repoda tutulmaz; kayıtlar yalnızca artifact'in kullanıcıya özel veritabanındadır.

claude.ai dışında açıldığında Claude ve kayıt kullanılamaz; sayfa yalnızca arayüzü gösterir.
