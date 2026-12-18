# Katılımcı ekranı (`screen/`)

Deneyi yürüten ekran: videoları plandaki sırayla oynatır, soruları ve anketi gösterir,
cevapları kaydeder ve kamera programına (`perception.logger`) video başladı/bitti bilgisini gönderir.
Ek paket gerekmez, repodaki `.venv` yeterli.

## Deney günü (her katılımcı için)

İki terminal açın, ikisinde de repo kökünde olun.

**1. terminal: kamera programı** (katılımcı kodunu yazın; isim yazmayın)
```powershell
.\.venv\Scripts\python.exe -m perception.logger --participant P01
```

**2. terminal: ekran** (gün boyunca açık kalabilir)
```powershell
.\.venv\Scripts\python.exe -m screen.server --open
```

Chrome'da `http://127.0.0.1:8780` açılır. Sonra:

1. Deneyci ekranında kodu (P01), grubu (G1–G4) ve deneyciyi seçin. "Kamera programı açık, yüz görünüyor" yazısını görün.
2. "Oturumu başlat" → ekran tam ekrana geçer, katılımcıya bırakın.
3. Akış: onam → demografik → kalibrasyon (ses kontrolü) videosu → 1. hikâye → 10 soru → robot anketi → 1 dk mola → 2. hikâye → 10 soru → robot anketi → tercih → teşekkür ve çalışmanın amacı.
   Kalibrasyon videosunda ve molada 15 sn sonra "Atla" düğmesi çıkar. Hikâye videoları atlanamaz.
4. Bitince kamera programını 1. terminalde **Ctrl+C** ile kapatın.
5. Yeni katılımcı: kamera programını yeni kodla başlatın, ekranda "Yeni oturum".

Katılımcı çekilmek isterse: **Ctrl+Shift+Q** (o ana kadarki cevaplar "aborted" olarak kaydedilir).
Kalibrasyon başarısız olursa ekran deneyciye "tekrarla / kamerasız devam" sorar.

## Gruplar

| Grup | 1. izlenen | 2. izlenen |
|---|---|---|
| G1 | A hareketsiz | B hareketli |
| G2 | A hareketli | B hareketsiz |
| G3 | B hareketsiz | A hareketli |
| G4 | B hareketli | A hareketsiz |

Her deneyci 8 katılımcısından her gruba 2 kişi koyar.

## Kayıtlar

`data/responses/<kod>_<tarih_saat>.json` ve `.csv` (her aşamadan sonra güncellenir; `data/` git'e gitmez).
CSV'de her cevap bir satırdır: `block` = consent / demographics / quiz / godspeed / control / closing.
Hikâye sorularında `correct` (1/0), `category` (hareket / hareketsiz), `order` (gösterilme sırası) ve
`rt_ms` (cevap süresi) vardır. Godspeed'de `category` = animacy / likeability, puan 1–5 (sol = 1).
`time` sütunu UTC'dir.

Soru sırası her katılımcıda farklıdır ama aynı kodla tekrar açılırsa aynı çıkar.

## Metinler

Ekrandaki bütün metinler `screen/content.json` içindedir (onam, demografik, Godspeed, kapanış).
Kod açmadan oradan düzenlenir. Deney başladıktan sonra değiştirmeyin.
Hikâye soruları Ebrar'ın `simulation/stories/story_X_questions.json` dosyalarından okunur.
Videolar `simulation/out/` klasöründen gelir (`moving` = kamera programına `gesture` olarak gider).
