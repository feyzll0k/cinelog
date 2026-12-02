# CineLog — Kullanıcı Kılavuzu

**Jira Görev:** `SCRUM-31`  
**Platform:** CineLog — Film Keşfetme ve İnceleme Platformu

---

## 1. Uygulamayı Başlatma ve Erişim

1. Terminalde sanal ortamı etkinleştirin ve Flask uygulamasını çalıştırın:
   ```bash
   source .venv/bin/activate
   flask --app backend.app run --debug
   ```
2. Tarayıcınızdan **`http://127.0.0.1:5000`** adresini açın.

### Hazır Demo Hesaplar (`database/seed.sql`)
Tüm demo hesapların şifresi **`CineLog123!`** şeklindedir:

| Kullanıcı Adı | Rol | Açıklama |
| :--- | :--- | :--- |
| `admin` | Yönetici (`admin`) | Tüm moderasyon ve kullanıcı yönetimi yetkilerine sahiptir. |
| `mod_feyza` | Moderatör (`moderator`) | Açık şikâyetleri inceleyip karara bağlayabilir. |
| `muratcan`, `sidrah`, `bilal`, `dogukan` | Üye (`member`) | Puanlama, inceleme, liste ve sosyal takip özellikleri için standart üyeler. |

---

## 2. Ana Sayfa (Keşfet) ve Film Arama

Uygulamayı açtığınızda doğrudan **Keşfet** ekranı sizi karşılar:
* Üst arama çubuğundan film adı yazarak (**Enter** veya **Ara**) TMDB veritabanı üzerinde canlı arama yapabilirsiniz.
* **Popüler** ve **En İyiler** sekmeleri arasında geçiş yapabilir, sayfanın altındaki **Önceki / Sonraki** butonlarıyla sayfalarda gezinebilirsiniz.
* Giriş yaptıysanız, üst bölümde takip ettiğiniz sinemaseverlerin son aktivitelerini özetleyen **Takip Ettiklerinden Son Aktiviteler** şeridi görünür.

![CineLog Keşfet Ekranı](screenshots/01-kesfet.png)

---

## 3. Kayıt Olma ve Giriş Yapma

1. Sağ üst köşedeki **Giriş Yap** butonuna tıklayın.
2. Yeni hesap açmak için **Kayıt Ol** sekmesine geçip kullanıcı adı (3–30 karakter, küçük harf/rakam/`_`), e-posta ve en az 8 karakterli şifre girin.
3. Mevcut hesabınızla giriş yapmak için kullanıcı adınızı veya e-posta adresinizi ve şifrenizi girin.

![CineLog Giriş ve Kayıt Modalı](screenshots/02-giris-kayit.png)

---

## 4. Film Detayı, Puanlama ve Spoiler Korumalı İnceleme

Herhangi bir film kartına tıkladığınızda **Film Detay Modalı** açılır:
* Filmin afişi, vizyon yılı, süresi, türleri, özeti, oyuncu kadrosu, **TMDB Puanı** ve yalnızca CineLog üyelerinin oylarından oluşan **CineLog Puanı** görüntülenir.
* **Puanlama (1–10):** Giriş yapmış üyeler 1–10 arası numaralardan birine tıklayarak puan verebilir, değiştirebilir veya **Sil** ile puanını kaldırabilir.
* **İnceleme Yazma:** Metin alanına görüşlerinizi yazın; sürprizbozan içeren yorumlar için **Spoiler içerir** kutucuğunu işaretleyin. Spoiler işaretli incelemeler diğer kullanıcılara bulanık görünür ve tıklandığında açılır.
* Kendi yazdığınız incelemeyi **Düzenle** veya **Sil** butonlarıyla yönetebilirsiniz.

![CineLog Film Detay Modalı](screenshots/03-film-detay.png)

---

## 5. İzleme Listesi (Watchlist) ve Özel Listeler

* Film detay modalındaki **+ İzleme Listeme Ekle** butonuyla filmi tek tıkla izleme listenize ekleyebilirsiniz.
* Üst menüdeki **Listelerim** sekmesinden:
  * **Yeni Özel Liste Oluştur** formunu kullanarak **Herkese Açık** veya **Özel** koleksiyonlar oluşturabilirsiniz.
  * Kendi listelerinizi açıp **Düzenle** ile adını/görünürlüğünü değiştirebilir, film çıkarabilir veya listeyi silebilirsiniz.
  * Sayfanın alt kısmındaki **Topluluk Listeleri (Herkese Açık)** bölümünden diğer kullanıcıların paylaştığı listeleri keşfedebilirsiniz.

![CineLog Listelerim ve Topluluk Listeleri Ekranı](screenshots/04-listeler.png)

---

## 6. Kullanıcı Takibi ve Sosyal Akış

* Üst menüdeki **Akış** sekmesine gidin.
* **Sinemaseverleri Keşfet & Takip Et** bölümünden kullanıcı arayabilir, **+ Takip Et** / **Takipten Çık** butonlarını kullanabilir ve bir kullanıcının adına tıklayarak herkese açık profilini, listelerini ve son incelemelerini görüntüleyebilirsiniz.
* Takip ettiğiniz kişilerin verdiği puanlar, yazdığı yayınlanmış incelemeler ve oluşturduğu herkese açık listeler **Takip Ettiklerinden Aktiviteler** akışında kronolojik olarak listelenir.

![CineLog Sosyal Akış Ekranı](screenshots/05-akis.png)

---

## 7. İçerik Şikâyet Etme ve Moderasyon / Yönetici Paneli

### Üye Olarak Şikâyet Bildirme
* Başka bir kullanıcının incelemesinin yanındaki **⚑ Şikayet Et** butonuna veya herkese açık bir listenin içindeki **⚑ Listeyi Şikayet Et** butonuna tıklayın.
* Sebep (`Spam`, `Hakaret / Uygunsuz İçerik`, `Uyarılmamış Spoiler`, `Diğer`) seçip isteğe bağlı açıklama ekleyin ve gönderin.

### Moderatör ve Yönetici İşlemleri
* Rolü `moderator` veya `admin` olan kullanıcıların üst menüsünde **Moderasyon** sekmesi otomatik görünür.
* **Şikâyet Yönetimi:** Moderatörler açık şikâyetleri filtreleyebilir; incelemeler için **İncelemeyi Gizle & Çöz**, listeler için **Listeyi Gizliye Al & Çöz** / **Listeyi Sil** veya şikâyeti **Reddet** işlemlerini uygulayabilir.
* **Kullanıcı Yönetimi (Yalnızca Admin):** Yönetici kullanıcıların rollerini (`member`, `moderator`, `admin`) güncelleyebilir veya uygunsuz hesapları **Askıya Al** / **Aktifleştir** ile kontrol edebilir. Askıya alınan hesaplar sisteme giriş yapamaz ve açık oturumları sonlandırılır.
