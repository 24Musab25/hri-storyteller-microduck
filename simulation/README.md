# Storytelling Microduck — simülasyon videoları

Microduck'ın MuJoCo simülasyonunda, hazır ONNX politikalarıyla (eğitim yok, CPU)
HRI deneyi videoları üretir. Anlatıcı hikâyeyi anlatır; robot konuşmaz, hikâyeyi
jestlerle canlandırır (**moving**) ya da ayakta dengede durur (**static**). İki koşulda ses,
süre (kare kare), kamera, arka plan ve ışık aynıdır.

**Hazır videolar `out/` içinde**, yeniden üretmeye gerek yok:
`A_moving.mp4`, `A_static.mp4`, `B_moving.mp4`, `B_static.mp4`, `calibration.mp4`,
dikkat çekme klipleri `attention_*.mp4`, jest zamanları `A_gestures.csv` / `B_gestures.csv`.

## Kurulum (yalnızca videoları yeniden üretmek için)

Bu klasör kendi başına çalışmaz: robot modeli, BAM aktüatör modeli ve
`scripts/infer_policy.py` [pollen-robotics/microduck_rl](https://github.com/pollen-robotics/microduck_rl)
reposundan gelir. Bu klasörü o reponun içine `story/` adıyla kopyalayın:

```bash
git clone https://github.com/pollen-robotics/microduck_rl
cd microduck_rl                                   # (Python 3.12 + uv gerekir)
cp -r <bu-repo>/simulation story                  # bu klasör -> microduck_rl/story
mkdir -p policies && cp story/setup/policies/* policies/   # hazır ONNX politikaları
uv run python story/setup/patch_windows.py        # yalnızca Windows: infer_policy.py'yi yamalar
uv run python story/check_outputs.py              # kurulum testi
```

Bundan sonraki tüm komutlar `microduck_rl/` kökünden çalıştırılır. microduck_rl'in kendi
dosyaları değiştirilmez (Windows yaması hariç). TTS ve Whisper paketleri
`uv run --with ...` ile o komut için geçici yüklenir.

## Klasör yapısı

```
story/
  README.md
  scene_story.xml        sahne (scene_allcollisions.xml'in kopyası): düz çim, sıcak gökyüzü, yumuşak ışık, sabit kamera
  sim.py                 headless simülasyon (scripts/infer_policy.py'den BAM + PolicyInference import eder)
  gestures.py            jest kütüphanesi (ad, süre, zamana göre komut)
  engine.py              zaman çizgisi: jestleri oynatır, 30 fps kare üretir, MP4 yazar, sesi ekler
  plan.py                kelime zamanları + jest planı -> jest zamanları (≥ 6 sn kuralı burada)
  story_render.py        ANA KOMUT: bir hikâye videosu üretir
  make_questions.py      soru taslağını (md) zamanlarla birlikte üretir, 5/5 dağılımını doğrular
  make_extras.py         calibration.mp4 + attention_*.mp4
  check_outputs.py       süre/kare kontrolü + kontrol kareleri
  test_gestures.py       her jesti ayrı 6 sn'lik test videosu olarak render eder
  tts.py                 geçici seslendirme (edge-tts) + kelime zamanları
  align_whisper.py       GERÇEK kayıt için kelime zamanları (faster-whisper + metin hizalama)
  stories/
    story_A.txt, story_B.txt                   hikâye metinleri
    story_X.mp3, story_X_words.json            geçici TTS sesi + kelime zamanları
    story_X_gestures.json                      jest planı: tetikleyici ifade -> jest
    story_X_questions.json                     soru kaynağı (soru, şıklar, cevap, "anchor" ifadesi)
    story_X_questions.md                       soru taslağı (otomatik; saniyeler + hareket/hareketsiz türü)
    calibration_tts.mp3                        "Ses seviyesini ayarlayabilirsiniz" sesi
  out/
    A_moving.mp4  A_static.mp4  B_moving.mp4  B_static.mp4
    A_gestures.csv  B_gestures.csv
    calibration.mp4  attention_sallama|merak|selam|heyecan.mp4
    check/   kontrol kareleri (sol = moving, sağ = static)
    tests/   jest ölçümleri (metrics.txt); test videoları `test_gestures.py` ile yeniden üretilir
  setup/
    patch_windows.py   infer_policy.py Windows yaması
    policies/          hazır ONNX politikaları (Apache-2.0, microduck politika seti)
```

## Komutlar (sırayla)

```bash
# 1) Geçici seslendirme (internet gerekir; iki hikâyede aynı ses ve hız)
uv run --with edge-tts python story/tts.py --story A
uv run --with edge-tts python story/tts.py --story B
#    varsayılan: tr-TR-EmelNeural, --rate -10%   (erkek ses: --voice tr-TR-AhmetNeural)

# 2) Soru taslağı + 5/5 kontrolü (ses/metin değişince tekrar çalıştır)
uv run python story/make_questions.py --story A
uv run python story/make_questions.py --story B

# 3) Videolar (dördü paralel çalışınca her biri ~19 dk; 20 çekirdekli makinede ölçüldü)
uv run python story/story_render.py --story A --condition moving
uv run python story/story_render.py --story A --condition static
uv run python story/story_render.py --story B --condition moving
uv run python story/story_render.py --story B --condition static

# 4) Ek videolar (~2 dk)
uv run python story/make_extras.py

# 5) Kontrol: süreler, çiftlerin kare sayısı, kontrol kareleri
uv run python story/check_outputs.py

# (isteğe bağlı) jestleri tek tek test et
uv run python story/test_gestures.py                 # hepsi
uv run python story/test_gestures.py bas_sallama donme
```

## Video kuralları (kodda sabit)

- 1280×720, 30 fps, H.264 + AAC. Video süresi = 1 sn sessizlik + ses + 1 sn sessizlik.
- Kamera sabit (`story_cam`, robotun 20° sağ-önünde), iki koşulda aynı.
- Başlamadan önce 2 sn kaydedilmeyen "ısınma": video sakin, ayakta duran robotla başlar.
- Jest, tetikleyici ifadenin ilk kelimesinden **0,3 sn önce** başlar (`lead_s`); jest bitince
  robot nötr duruşa (sıfır komut, kafa düz) döner.
- Bir jestin bitişi ile sonrakinin başlangıcı arası **≥ 6 sn** (`min_gap_s`). İhlal eden
  jest uyarıyla atlanır; `--strict` verilirse hata verilir.
- Hareket anı penceresi = jest başlangıcı −1 sn … +3 sn. CSV ve md bu tanımı kullanır.
- Rastgelelik yok: aynı girdiler kare kare aynı videoyu üretir (doğrulandı).
- Robot düşerse (gövde eğimi > 45° ya da gövde yüksekliği < 45 mm) render, hangi jestte
  ve hangi saniyede düştüğünü yazarak hata ile durur.

`X_gestures.csv` sütunları (saniyeler videonun kendi zaman çizgisine göre, baştaki 1 sn dahil):
`jest_adi, baslangic_sn, bitis_sn, tetikleyici_kelime, tetikleyici_sn, pencere_basi, pencere_sonu`.

## Gerçek ses kaydı gelince

1. Kaydı koy: örn. `story/stories/kayit_A.wav` (mp3/wav/m4a olur). Kayıt metne birebir
   uymalı. Küçük sapmalar sorun değil, hizalama bunları tolere eder.
2. Kelime zamanlarını çıkar (ilk çalıştırmada ~480 MB model indirilir, CPU'da birkaç dakika):
   ```bash
   uv run --with faster-whisper python story/align_whisper.py --story A --audio story/stories/kayit_A.wav --out story/stories/kayit_A_words.json
   ```
   Betik Whisper'ın tanıdığı kelimeleri hikâye metnine hizalar. Çıktı, metnin kendi
   kelimeleri ve zamanlarıdır; bu yüzden tetikleyiciler isim yanlış yazılsa bile eşleşir.
   Eşleşme oranı %85'in altındaysa uyarı verir.
3. Soru taslağını yeni zamanlarla üret ve 5/5 dağılımını kontrol et:
   ```bash
   uv run python story/make_questions.py --story A --words story/stories/kayit_A_words.json
   ```
4. Videoları yeniden üret:
   ```bash
   uv run python story/story_render.py --story A --condition moving --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   uv run python story/story_render.py --story A --condition static --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   uv run python story/check_outputs.py
   ```
   (`--out-dir` ile TTS videolarının üzerine yazmadan başka klasöre de üretebilirsiniz.)

Metni değiştirirseniz: tetikleyici ifadeler (`story_X_gestures.json`) ve soru anchor'ları
(`story_X_questions.json`) metinde birebir geçmeli. Geçmiyorsa betik hangi ifadenin
bulunamadığını söyler. Bir ifade metinde birden çok kez geçiyorsa `occurrence` ile
kaçıncısı olduğunu seçin.

## Hikâyeler

| | A: Pıtır ile Gümüş Zil | B: Fındık ile Bakır Fener |
|---|---|---|
| kelime / cümle | 318 / 36 | 320 / 36 |
| TTS süresi | 182,5 sn | 185,7 sn |
| jest sayısı | 8 | 8 |

İki hikâye aynı iskeleti izler: aynı sahne sırası, aynı 8 jest türü ve aynı sırada, aynı tür
somut bilgiler (renk, gün, yaş, kardeş sayısı, hayvan sayısı / sol taraftaki nesne, isim,
iz, yer, şarkı/bilmece konusu). Jest cümlelerinde soru cevabı, tetikleyici fiilden hemen
sonra (1–5 kelime içinde) gelir, ki hareket penceresine düşsün. Sınıflandırma
`make_questions.py` tarafından gerçek kelime zamanlarından hesaplanır. TTS ile sonuç:
A ve B'de 5 hareket anı / 5 hareketsiz an.

## Jest kütüphanesi

Hepsi tek politika (`velstand.onnx`: yürüme + kafa pozu + gövde pozu) içinde. Sadece
`oturma` (sitstand) ve `yerden_alma` (ground pick) politika değiştirip velstand'e geri döner.

| jest | süre | hikâyede | not |
|---|---|---|---|
| etrafa_bakma | 3,6 sn | ✔ | kafa önce sola, sonra sağa |
| egilme | 2,5 sn | ✔ | gövde ~9° öne + kafa aşağı (selam) |
| yere_bakma | 3,0 sn | ✔ | kafa aşağı, tut, dön |
| kafa_egme | 2,2 sn | ✔ | merakla kafa yana (roll + biraz yaw) |
| yukari_bakma | 3,0 sn | ✔ | kafa yukarı (gökyüzü/ağaç tepesi) |
| bas_sallama | 2,2 sn | ✔ | evet, 3 baş sallama |
| yerden_alma | 3,6 sn | ✔ | ground-pick politikası: eğilip gagayla yere dokunur, kalkar |
| donme | 6,5 sn | ✔ | yerinde 360° tur (~4 sn), sonra kapalı döngüyle başlangıç yönüne oturur |
| bas_hayir | 2,2 sn | – | hayır, kafa sağa-sola |
| heyecan | 2,4 sn | – (kalibrasyonda) | yukarı bakıp hızlı kafa kıpırdatma |
| sasirma | 2,0 sn | – | kafa hızla geri/yukarı |
| uzgun | 3,2 sn | – | kafa öne düşük |
| dikkat_* (4 adet) | 3,2 sn | attention klipleri | yüzü kameraya çevirip salla / yatır / selam / kıpırda |
| oturma | 8,5 sn | – | sitstand ile oturur-kalkar, sonra yönünü düzeltir. Çalışıyor ama uzun ve robot ~6 cm geri kayıyor |
| yurume_ileri | 9,5 sn | – | ~10 cm ileri, 180° dön, geri gel, 180° dön. Çalışıyor ama çok uzun (pencere tasarımına uymuyor) ve kameraya en yakın anda kafa kadrajın üst kenarına değiyor |

Ölçülen işaret kuralları ve sınırlar `gestures.py` başındaki açıklamada. Kısaca:
`head_pitch +` aşağı, `head_yaw +` robotun soluna bakar; gövde z ve gövde yaw komutları
velstand tarafından takip edilmiyor; geri ve yana yürüme bu ölçekte tepki vermiyor.

**Gaga:** modelde gaga eklemi yok (`soft_mouth_top` sabit görsel parça), bu yüzden
"gaga açma / şaşırma" mimiği yapılamıyor. Duygu yalnızca kafa ve gövdeyle veriliyor.
