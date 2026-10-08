# claude-hafiza

Claude Code için proje bazlı hafıza. Bir klasörde açarsın, o klasörde başlattığın her yeni oturum önceki oturumlarda ne yapıldığını bilerek başlar ve kendi yaptığını da hafızaya yazar.

- **Sen açmadıkça yok.** Kurulum sadece üç komut ekler. Hafıza, `/hafiza` yazdığın klasörde çalışır; diğer projelerine dokunmaz.
- **Her şey projenin içinde.** Notlar `hafiza/` klasöründe düz markdown dosyaları olarak durur; açıp okuyabilir, elle düzeltebilirsin.
- **Ekstra servis yok.** Arka plan süreci, veritabanı, API anahtarı ya da ikinci bir model yok. Tek Python dosyası ve Claude Code'un kendi hook'ları.

## Kurulum

Python 3 ve Claude Code gerekir.

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/thehypr43/claude-hafiza/main/install.ps1 | iex
```

**macOS / Linux:**

```sh
curl -fsSL https://raw.githubusercontent.com/thehypr43/claude-hafiza/main/install.sh | sh
```

Komut üç dosyayı `~/.claude/skills/` altına indirir, başka hiçbir şeye dokunmaz. Güncellemek için aynı komutu tekrar çalıştır.

> Windows'ta masaüstü uygulamasıyla (Code sekmesi) denendi. macOS ve Linux denenmedi.

## Kullanım

| Komut | Ne yapar |
| :- | :- |
| `/hafiza` | Bulunduğun proje klasöründe hafızayı açar. |
| `/hafiza-kontrol` | Sağlık kontrolü: hook'lar çalışıyor mu, kaç kayıt var, sorun var mı. |
| `/hafiza-kapat` | Hafızayı kapatır. `hafiza/` klasörü ve içindekiler silinmez; tekrar `/hafiza` yazınca kaldığı yerden devam eder. |

1. Claude Code'da proje klasörünü seçip bir oturum aç.
2. `/hafiza` yaz.
3. Bundan sonra o klasörde açtığın her yeni oturumda hafıza kendiliğinden yüklenir. Tekrar çağırmana gerek yok.

Bir mesajda hafızaya yazılmasını istemiyorsan mesajın içine `[nolog]` yaz. Önemli bir şeyin kaydedildiğinden emin olmak istiyorsan "bunu kaydet" demen yeterli.

## Nasıl çalışır

**Okuma.** Oturum başlarken bir hook, `hafiza/` içindeki durumu, tercihleri, karar başlıklarını ve kayıt listesini modele verir. Model ilk mesajına cevap vermeden önce projede nerede kalındığını bilir.

**Yazma.** Model bir işi bitirirken o işin kaydını kendisi yazar. Unutursa hook devreye girer: dosya değiştirdiği halde kayıt yazmadan cevabı bitirmeye çalışırsa bir kere durdurulur ve yazması istenir. Yine yazmazsa bu, sonraki oturumun başında "şu dosyalar değişti ama kaydı yok" diye hatırlatılır.

**Kayıtlar konu başınadır.** Bir oturumda dört farklı iş yaptırırsan dört ayrı kayıt oluşur. Dosya adı tarihi ve konuyu söyler: `2026-10-09_login-fix.md`.

**Arşiv.** Aktif kayıtların toplam boyutu sınırı (varsayılan yaklaşık 10.000 token) aşınca en eski kayıtlar, içine dokunulmadan `hafiza/arsiv/` altına taşınır. Her konunun en son kaydı her zaman aktif kalır. Arşiv otomatik yüklenmez; model gerektiğinde arar.

### Klasör yapısı

```
proje/
├── .claude/settings.local.json   hook'lar ve hafiza/ için yazma izni
└── hafiza/
    ├── STATE.md         projenin şu anki durumu
    ├── DECISIONS.md     kararlar, sebepleri, reddedilen alternatifler
    ├── PREFERENCES.md   senin bu projedeki tercihlerin
    ├── config.json      sınırlar
    ├── kayitlar/        konu başına tarihli iş kayıtları
    └── arsiv/           eski kayıtlar, aya göre
```

### Bir kayıt neye benzer

```markdown
# 2026-10-09 - login-fix
summary: Login now survives a page refresh; token refresh is still untested.

## Goal
## Done
## Why
## Dead ends
## Left as
## Next
```

Notlar İngilizce tutulur (daha az token). Model her bilgiyi kaynağına göre işaretler: `[ran]` kendi çalıştırıp gördü, `[user]` sen söyledin, `[assumed]` doğrulanmadı. Biçime uymayan kayıt hook tarafından reddedilir.

## Ayarlar

`hafiza/config.json`:

| Ayar | Varsayılan | Anlamı |
| :- | :- | :- |
| `active_token_budget` | 10000 | Aktif kayıtların toplam boyut sınırı. Aşılınca en eskiler arşive gider. |
| `chars_per_token` | 4 | Token tahmini için karakter/token oranı. |
| `record_max_chars` | 2500 | Tek bir kaydın üst sınırı. |
| `state_max_chars` | 3000 | `STATE.md` üst sınırı. |
| `remind_after_prompts` | 8 | Bu kadar mesajdır hafızaya yazılmadıysa modele hatırlatma yapılır. |

## Bilinen sınırlar

- Hook kaydın **biçimini** kontrol eder, **doğruluğunu** edemez. Model yanlış bir şey yazarsa onu sen düzeltirsin.
- Sadece modelin kendi düzenlediği dosyalar izlenir. Çalıştırdığı bir komutun değiştirdiği dosyalar ve senin elle yaptığın değişiklikler izlenmez.
- Dosya değişmeyen konuşmalar (bir karar, senin söylediğin bir test sonucu) için garanti yoktur; kurala ve mesaj sayacına bağlıdır.
- Git worktree içinde açılan oturumda yazılan hafıza, birleştirilene kadar o kopyada kalır. Hook bunu oturum başında söyler.
- Hook'lar bu bilgisayardaki Python ve script yoluna bağlıdır. Projeyi başka bilgisayara taşırsan orada da kurup proje klasöründe `/hafiza` yaz; mevcut `hafiza/` klasörü korunur.

## Kaldırma

Bir projede kapatmak için o projede `/hafiza-kapat` yaz. Sistemi tamamen kaldırmak için `~/.claude/skills/` altındaki `hafiza`, `hafiza-kontrol` ve `hafiza-kapat` klasörlerini sil.

## Lisans

[MIT](LICENSE)
