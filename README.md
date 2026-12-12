# hri-storyteller-microduck

AID 466 Human-Robot Interaction term project: effects of robot gestures on
listener attention and recall.

## Kurulum (Linux)

```bash
git clone https://github.com/24Musab25/hri-storyteller-microduck.git
cd hri-storyteller-microduck
./setup.sh
source .venv/bin/activate
```

## Kamera / dikkat kaydı

Kurulum kontrolü (görüntüyü gösterir, deneyde kullanmayın):

```bash
python -m perception.logger --participant TEST --preview
```

Deneyde, her katılımcı için bir kez:

```bash
python -m perception.logger --participant P01
```

Görüntü kaydedilmez. Sayısal veriler `data/` klasörüne yazılır; bu klasör git'e
girmez, üniversite sürücüsüne yedekleyin.

## Arayüzün göndermesi gereken olaylar

`POST http://127.0.0.1:8765/event` (JSON):

| event | ne zaman |
|---|---|
| `calibration_start` / `calibration_end` | hikâyesiz kalibrasyon videosunun başı / sonu |
| `playback_start` / `playback_end` | hikâye videosunun başı / sonu |

```js
const send = (body) => fetch("http://127.0.0.1:8765/event", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify(body),
});
video.addEventListener("playing", () =>
  send({event: "playback_start", session: 1, story: "A", condition: "gesture"}), {once: true});
video.addEventListener("ended", () =>
  send({event: "playback_end", session: 1, story: "A", condition: "gesture"}));
```

`GET /status` yüzün görülüp görülmediğini ve kalibrasyonun tutup tutmadığını döner.

## Dedektör doğrulaması

```bash
python -m perception.validate --person ekip1
```

"Ekrana bakıyor" = yüz görünüyor, baş ekrana dönük, gözler açık ve yana/aşağı
kaymamış (`screen_facing`). Yalnız baş yönüne göre olan sonuç ayrıca
`screen_facing_head` sütununa yazılır. CSV ham kare değerlerini tutar; 0,4 sn'den
kısa, yalnız gözden kaynaklanan kesintiler (göz kırpma) analiz sırasında
"bakıyor" sayılır. Başı dönük ama gözü ekranda olan kişi
"bakmıyor" sayılır (bilinen sınırlılık).

Ekip üyeleri yapar. Eşikler `perception/config.json` içindedir; doğrulamadan
sonra sabitlenir ve **deney başladıktan sonra değiştirilmez**.

## Testler

```bash
python -m pytest
```

## Dikkat analizi ve grafikler

Gerçek veriyle (`data/` içinde katılımcı başına bir `P01_*.csv`, `stimuli/`
içinde `timeline_A.json` ve `timeline_B.json`):

```bash
python -m analysis.attention
```

Sahte veriyle deneme:

```bash
python -m analysis.fake_data
python -m analysis.attention --data data/fake --timelines data/fake --out results/fake
```

Çıktılar `results/` altında: `timeseries.png`, `conditions.png`, `sessions.csv`,
`tests.csv`. Zaman çizelgesinde `duck_action` alanı dolu her kayıt jest sayılır.
