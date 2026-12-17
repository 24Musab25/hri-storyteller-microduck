# Storytelling Microduck

AID 466 dönem projesi: robotun jestleri dinleyicinin dikkatini ve hikâyeyi
hatırlamasını etkiliyor mu?

Bu repoda şu an **kamera / dikkat ölçümü** ve **dikkat analizi** var.

> ### 📌 Ebrar ve Zümral: kamera testini yapıp sonucu Musab'a atın
>
> 1. Aşağıdaki kurulumu yapın.
> 2. Testi çalıştırın (~1,5 dk): `python -m perception.validate --person ebrar` (ya da `zumral`)
> 3. `data/validation_..._*.csv` dosyasını **Musab'a mesajla atın**. Git'e eklemeyin.
>
> Testte: ekrandaki yazıyı takip edin, ~60 cm uzakta oturun, telefonu kucağınızda
> tutun. "Baş sabit" adımlarında yalnızca gözünüzü oynatın. Gözlük takıyorsanız
> takılı kalsın.
> Ek olarak ebrar dikkat dağıldığında kullanıcıyı uyaracak microduck hareketi videosunu da oluşturunca Musab'a salla.

## Kurulum (bir kez)

```bash
git clone https://github.com/24Musab25/hri-storyteller-microduck.git
cd hri-storyteller-microduck
./setup.sh
```

Her yeni terminalde önce: `source .venv/bin/activate`

## Komutlar

| Komut | Ne yapar |
|---|---|
| `python -m perception.validate --person ADIN` | Kamera doğru ölçüyor mu testi (~1,5 dk). Ekrandaki yazıyı takip et, telefonu kucağında tut. |
| `python -m perception.logger --participant TEST --preview` | Kamerayı görüntülü dener. Çıkış: `q`. |
| `python -m perception.logger --participant P01` | **Deneyde:** katılımcının bakışını kaydeder. Katılımcı başına bir kez. Çıkış: `Ctrl+C`. |
| `python -m analysis.attention` | Deney bitince grafik ve testleri `results/` içine çıkarır. |
| `python -m analysis.fake_data` | Analizi denemek için sahte veri üretir. |
| `python -m pytest` | Kod bozulmuş mu kontrol eder. |

Sahte veriyle analiz denemesi:

```bash
python -m analysis.fake_data
python -m analysis.attention --data data/fake --timelines data/fake --out results/fake
```

Denemelerde `P01` gibi gerçek kod kullanma; aynı koddan iki dosya olursa analiz durur.

## Veri

- Görüntü kaydedilmez, yalnızca sayılar `data/` içine CSV olarak yazılır.
- `data/` git'e gitmez. Deney verisini üniversite sürücüsüne yedekle.

"Ekrana bakıyor" = baş ekrana dönük, gözler açık ve yana/aşağı kaymamış. Eşikler
`perception/config.json` içinde; **deney başladıktan sonra değiştirilmez.**

## Katılımcı ekranını yapan için

Ekran, kamera programına videonun ne zaman başladığını haber vermeli:

```js
const send = (body) => fetch("http://127.0.0.1:8765/event", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify(body),
});

const info = {session: 1, story: "A", condition: "gesture"}; // veya "static"
video.addEventListener("playing", () => send({event: "playback_start", ...info}), {once: true});
video.addEventListener("ended", () => send({event: "playback_end", ...info}));
```

Hikâyesiz kalibrasyon videosunun başında `calibration_start`, sonunda
`calibration_end` gönder. `http://127.0.0.1:8765/status` içinde
`"calibrated": true` görünmüyorsa kalibrasyonu tekrarla.

## Jestleri hazırlayan için

Analiz, jest anlarını `stimuli/timeline_A.json` ve `timeline_B.json`
dosyalarından okur:

```json
[{"timestamp_sec": 12.4, "narration": "...", "duck_action": "nod", "quiz_tag": "q1"}]
```

`duck_action` dolu olan her satır jest sayılır; jest yoksa `""` yaz.

## Simülasyon videoları (`simulation/`)

Hikâye videoları MuJoCo simülasyonunda, Microduck'ın hazır politikalarıyla üretildi.
Ayrıntılar ve yeniden üretme adımları: [`simulation/README.md`](simulation/README.md).

**v2:** göl kıyısında üç set var: yuva (sabah), değirmen yolu (öğle) ve piknik (gün
batımı). Setler arasında fade ile geçiliyor. S2 ve S3'te ikinci bir robot (arkadaş)
sahnede. moving'de Pıtır sahneye yürüyerek girer, arkadaşına selam verir, düşen zili
gagasıyla alır, piknikte oturup yer. static'te yerinde durur. Bunun dışında her şey iki
koşulda aynıdır: setler, geçişler, zilin düşmesi, arkadaşın tepkileri, ses ve kare sayısı.

- `simulation/out/`: `A_moving.mp4`, `A_static.mp4`, `B_moving.mp4`, `B_static.mp4`
  (iki koşul kare kare aynı uzunlukta), `calibration.mp4` (~40 sn) ve dikkat dağılınca
  gösterilecek kısa klipler `attention_*.mp4` (3,6 sn).
- `simulation/out/A_gestures.csv`, `B_gestures.csv`: her olayın başlangıç/bitiş zamanı
  ve sahnesi, videonun zaman çizgisine göre. `robot` sütunu:
  - `pitir`: yalnız moving'de; hareket penceresi = başlangıç −1 sn … +3 sn.
  - `friend` ve `dunya` (sahne geçişi, zil): iki videoda da.
- `simulation/stories/`: hikâye metinleri, geçici TTS sesi, soru taslakları
  (`story_X_questions.md`, 5 hareket anı + 5 hareketsiz an). İlk sürüm `stories/v1/` içinde.

## Git

Herkes `main`'e, kendi klasörünü gönderir:

```bash
git pull --rebase
git add KLASORUN
git commit -m "ne yaptın"
git push
```

`git add .` ve `git push --force` kullanma.
