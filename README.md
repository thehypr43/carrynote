# claude-hafiza

Claude Code için proje bazlı hafıza. Bir klasörde açarsın, o klasörde başlattığın her yeni oturum önceki oturumlarda ne yapıldığını bilerek başlar. Yapılanları hafızaya ya sen istediğinde (manuel) ya da model her işten sonra kendiliğinden (otomatik) yazar.

- **Sen açmadıkça yok.** Kurulum sadece birkaç komut ekler. Hafıza, `/hafiza-baslat` yazdığın klasörde çalışır; diğer projelerine dokunmaz.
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

Komut dosyaları `~/.claude/skills/` altına indirir, başka hiçbir şeye dokunmaz. Güncellemek için aynı komutu tekrar çalıştır.

> Windows'ta masaüstü uygulamasıyla (Code sekmesi) denendi. macOS ve Linux denenmedi.

## Kullanım

| Komut | Ne yapar |
| :- | :- |
| `/hafiza-baslat` | Bulunduğun proje klasöründe hafızayı kurar. Manuel modda başlar. |
| `/hafiza-manuel` | O oturumda olanları hafızaya kaydeder. Oturum sonunda çağırırsın. |
| `/hafiza-oto` | Otomatik moda geçer: model her işten sonra kaydı kendisi yazar. Hafıza kurulu değilse önce kurar. |
| `/hafiza-kapat` | Otomatik yazmayı kapatır, manuel moda döner. `/hafiza-kapat tamamen` hafızayı o klasörde tümüyle kapatır. `hafiza/` klasörü silinmez. |
| `/hafiza-kontrol` | Sağlık kontrolü: hangi modda, hook'lar çalışıyor mu, kaç kayıt var, sorun var mı. |

1. Claude Code'da proje klasörünü seçip bir oturum aç.
2. `/hafiza-baslat` yaz.
3. Bundan sonra o klasörde açtığın her yeni oturumda hafıza kendiliğinden yüklenir.
4. Oturumun sonunda `/hafiza-manuel` yaz; model o oturumda olanları kaydeder.

### İki mod

| | Manuel (varsayılan) | Otomatik |
| :- | :- | :- |
| Okuma | Her oturum başında, kendiliğinden | Her oturum başında, kendiliğinden |
| Yazma | Sen `/hafiza-manuel` yazınca | Model her işten sonra kendisi |
| Ek maliyet | Yok; sadece oturum başındaki okuma | Her işte bir kayıt yazımı |
| Unutursan | O oturum kaydedilmez; sonraki oturum bunu söyler | Hook modeli durdurup yazdırır |

Manuel modda `/hafiza-manuel`'den sonra bir şey yazarsan model onu yönlendirme olarak alır: `/hafiza-manuel sadece kamera kısmını kaydet`.

Uzun bir oturumda eski mesajlar sıkıştırılırsa (context dolunca olur) baştaki ayrıntılar kayda tam geçmeyebilir. Sıkıştırma olduğunda model sana `/hafiza-manuel` çalıştırmanı söyler; uzun işlerde arada bir kere çağırmak daha sağlamdır.

Otomatik modda bir mesajın kaydedilmesini istemiyorsan mesajın içine `[nolog]` yaz.

## Nasıl çalışır

**Okuma.** Oturum başlarken bir hook, `hafiza/` içindeki durumu, tercihleri, karar başlıklarını ve kayıt listesini modele verir. Model ilk mesajına cevap vermeden önce projede nerede kalındığını bilir.

**Yazma, manuel mod.** `/hafiza-manuel` yazınca model oturumun tamamına bakar, sonraki oturumun bilmesi gerekmeyen ufak işleri eler, kalanı konulara ayırıp kaydeder ve neyi kaydedip neyi dışarıda bıraktığını söyler. Çağırmadan kapatırsan, hangi dosyaların değiştiği sessizce not edildiği için sonraki oturum "geçen sefer şu dosyalar değişti ama kaydedilmedi" diye başlar.

**Yazma, otomatik mod.** Model bir işi bitirirken o işin kaydını kendisi yazar. Unutursa hook devreye girer: dosya değiştirdiği halde kayıt yazmadan cevabı bitirmeye çalışırsa bir kere durdurulur ve yazması istenir. Yine yazmazsa bu, sonraki oturumun başında hatırlatılır.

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
    ├── config.json      mod ve sınırlar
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
| `mode` | `manual` | `manual` ya da `auto`. Komutlar değiştirir, elle dokunmana gerek yok. |
| `active_token_budget` | 10000 | Aktif kayıtların toplam boyut sınırı. Aşılınca en eskiler arşive gider. |
| `chars_per_token` | 4 | Token tahmini için karakter/token oranı. |
| `record_max_chars` | 2500 | Tek bir kaydın üst sınırı. |
| `state_max_chars` | 3000 | `STATE.md` üst sınırı. |
| `remind_after_prompts` | 8 | Otomatik modda, bu kadar mesajdır hafızaya yazılmadıysa modele hatırlatma yapılır. |

## Bilinen sınırlar

- Hook kaydın **biçimini** kontrol eder, **doğruluğunu** edemez. Model yanlış bir şey yazarsa onu sen düzeltirsin.
- Sadece modelin kendi düzenlediği dosyalar izlenir. Çalıştırdığı bir komutun değiştirdiği dosyalar ve senin elle yaptığın değişiklikler izlenmez.
- Otomatik modda dosya değişmeyen konuşmalar (bir karar, senin söylediğin bir test sonucu) için garanti yoktur; kurala ve mesaj sayacına bağlıdır.
- Manuel modda `/hafiza-manuel` çağrılmayan oturum kaydedilmez. Sonraki oturum sadece hangi dosyaların değiştiğini bilir, neden değiştiğini bilmez.
- Git worktree içinde açılan oturumda yazılan hafıza, birleştirilene kadar o kopyada kalır. Hook bunu oturum başında söyler.
- Hook'lar bu bilgisayardaki Python ve script yoluna bağlıdır. Projeyi başka bilgisayara taşırsan orada da kurup proje klasöründe `/hafiza-baslat` yaz; mevcut `hafiza/` klasörü ve modu korunur.

## Kaldırma

Bir projede tümüyle kapatmak için o projede `/hafiza-kapat tamamen` yaz. Sistemi bilgisayardan kaldırmak için `~/.claude/skills/` altındaki `hafiza` ile başlayan klasörleri sil.

## Lisans

[MIT](LICENSE)
