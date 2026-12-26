# mikrotik-hotspot-lab

Küçük bir MikroTik yönlendirici üzerinde misafir Wi-Fi laboratuvarı: harici portallı HotSpot (captive portal), misafir başına hız sınırı, WireGuard üzerinden kısıtlı RouterOS API, IPFIX ile NAT kaydı ve RFC 3161 zaman damgası.

İngilizce ve ayrıntılı anlatım: [README.md](README.md)

## Bu laboratuvar hakkında

Bu laboratuvar üzerinde stajım sırasında çalıştım; depoda öğrendiklerimi paylaşıyorum. Konuların çoğu benim için yeniydi, bu yüzden notlarda neyi yanlış yaptığım ve nasıl fark ettiğim de var.

- **Bilerek anonim.** Şirketin, ürünün, müşterilerin ve şubelerin adı geçmez. Genel IP adresleri, ağ adları ve hesaplar yer tutucularla değiştirildi. Komutlardaki özel IP adresleri lab'ın iç ağına aittir, internetten erişilemez.
- **Resmî bir yayın değil.** Şirket adına konuşmaz, canlı sistemlerini anlatmaz.
- **Her şey burada değil.** NAT kaydı toplayıcısı ve zaman damgası istemcisi [06](docs/06-ipfix-nat-logging.md) ve [07](docs/07-time-stamps.md) numaralı bölümlerde anlatılır, ama kodları yoktur: şirket için yapılan işle örtüşüyorlar.
- **Yalnız yapılanlar.** Denenmeyen ya da nedeni not edilmemiş şeyler metinde açıkça belirtilir.

Bu depo hazır bir ürün değildir. Laboratuvar notlarını, örnek yönlendirici komutlarını ve test araçlarını içerir. Harici portal depoda yoktur.

## Donanım

MikroTik hAP lite (tek çekirdek, 32 MB RAM, 10/100 port, 2,4 GHz), RouterOS 7.20.6.

## Klasörler

| Klasör | İçerik |
|---|---|
| [docs/](docs/) | 01-09 arası bölümler ve [karar kayıtları](docs/decisions.md) |
| [routeros/](routeros/README.md) | Açıklamalı örnek `.rsc` dosyaları (gerçek değerler yerine yer tutucu) |
| [scripts/](scripts/README.md) | HotSpot inceleme, giriş testi ve paket yakalama araçları |

Her kod klasörünün kendi README dosyası, içindeki her dosyanın ne yaptığını ve nasıl çalıştırıldığını anlatır (İngilizce).

## Neler ters gitti

- Varsayılan FastTrack kuralı HotSpot kuyruklarını atlıyordu: 2M/2M sınırlı misafirde 50-60 Mbps indirme ölçüldü.
- DHCP DNS vermiyordu (`dns-none=yes`): telefonlarda "ağda oturum aç" uyarısı çıkmadı.
- Sayfa uzun süre açık kalınca CHAP değerinin süresi doldu: `no chap for http-chap login method`.
- Aynı anda birkaç API oturumu yönlendiricinin işlemcisini %100'e çıkardı.
- Zaman damgası sunucusu isteklerimizi reddetti; resmî istemcinin gönderdiği isteği yerelde yakalayıp bizimkiyle karşılaştırarak çözdük.

Ayrıntılar ve çözümler: [sorun giderme tablosu](docs/09-troubleshooting.md).

## Sınırlar ve güvenlik

- Giriş sayfası şifresiz HTTP ile çalışır; bu yüzden paket yakalama dosyaları gizli veri içerir.
- RouterOS API portu (8728) şifresizdir; yalnız yönetim ağından ya da WireGuard üzerinden kullanılır.
- Zaman damgası yalnız test hesabıyla denendi.
- IPFIX dışa aktarımı açıkken yönlendirici işlemci yükü kaydedilmedi; gerçek telefonla uçtan uca sorgu sonucu da kayıtlı değil.
- `.rsc` dosyaları örnektir: okuyun, yer tutucuları doldurun, Safe Mode ile uygulayın.
- Yakalama dosyalarını, raporları, `snapshots/` klasörünü, NAT kayıtlarını, sertifikaları ve `.env` dosyalarını asla commit etmeyin.
- NAT kayıtları kişisel veri içerir: erişimi kısıtlayın, her sorguyu kaydedin. Bu bir hukuki tavsiye değildir.

## Lisans

[MIT](LICENSE)
