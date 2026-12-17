# Storytelling Microduck — deney videoları (v2)

Microduck'ın MuJoCo simülasyonunda, hazır ONNX politikalarıyla (eğitim yok, CPU)
HRI deneyi videoları üretir. Anlatıcı hikâyeyi anlatır, robot konuşmaz.

**v2 dünyası.** Göl kıyısında üç set vardır: **S1** yuva (sabah), **S2** değirmen yolu ve
büyük ağaç (öğle), **S3** göl kenarında piknik (gün batımı). Sahne geçişleri fade ile
yapılır. Gökyüzü ve ışık set ile birlikte değişir, bulutlar kayar, değirmen döner, böylece
"zaman geçiyor" hissi verilir. İkinci bir robot olan **arkadaş** (turkuaz) S2 ve S3'te
sahnededir.

- **moving:** Pıtır hikâyeyi canlandırır. Sahneye yürüyerek girer, etrafına bakar,
  arkadaşına dönüp selam verir, düşen zili gagasıyla alır, piknikte oturup gagalayarak yer.
- **static:** Pıtır bütün video boyunca yerinde, ayakta dengede durur.

İki koşulda **her şey aynıdır**: ses, süre (kare kare), setler ve geçişler, kamera,
ışık, gökyüzü, bulutlar, zilin düşmesi ve arkadaşın tepkileri. Tek fark Pıtır'ın jestleridir.

Tüm komutlar repo kökünden (`microduck_rl/`) çalıştırılır. Repodaki orijinal dosyalara
dokunulmaz, her şey bu klasördedir. `pyproject.toml` da değişmedi: TTS ve Whisper paketleri
`uv run --with ...` ile o komut için geçici yüklenir.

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
story/   (bu repoda: simulation/)
  setup/                 kurulum: hazır ONNX politikaları + Windows yaması
  scene_world.xml        v2 sahnesi (robotsuz): göl, üç set, ışıklar, kameralar, mocap süsler (bulut, değirmen, zil, fener)
  world.py               iki robotlu dünya: robotları MjSpec ile ekler, BAM aktüatör, her robota kendi politika durumu
  gestures.py            jest kütüphanesi (v1 ve v2 ortak)
  engine_world.py        v2 zaman çizgisi: robot olayları + dünya olayları (sahne geçişi, zil), 30 fps kareler
  engine.py              v1 zaman çizgisi + ortak MP4 yazıcı / ses ekleme
  plan.py                kelime zamanları + plan JSON -> olay zamanları (≥ 6 sn kuralı, geçiş kontrolü)
  story_render.py        ANA KOMUT: bir hikâye videosu
  dry_run.py             render etmeden tüm hikâyeyi simüle eder (~20 sn): düşme, eğim, konum hatası
  make_questions.py      soru taslağı (md) + 5/5 doğrulaması
  make_extras.py         calibration.mp4 + attention_*.mp4
  check_outputs.py       süre/kare kontrolü + kontrol kareleri + "jest dışında aynı sahne" kontrolü
  test_world_gestures.py v2 jest testleri (giris, selam_arkadas, yemek, yerden_alma, sahne geçişi)
  test_world.py          dünya robotu == scripts/infer_policy.py PolicyInference (gözlem farkı 4e-9)
  tts.py, align_whisper.py   geçici seslendirme / gerçek kayıt için kelime zamanları
  sim.py, scene_story.xml, test_gestures.py   v1 (tek robot, tek kamera); hâlâ çalışır
  stories/
    story_X.txt                     hikâye metni
    story_X.mp3, story_X_words.json geçici TTS + kelime zamanları
    story_X_plan.json               PLAN: setler, sahne geçişleri, zil, Pıtır ve arkadaş jestleri
    story_X_questions.json / .md    soru kaynağı / otomatik taslak
    v1/                             ilk sürümün hikâyeleri ve planları
  out/
    A_moving.mp4  A_static.mp4  B_moving.mp4  B_static.mp4
    A_gestures.csv  B_gestures.csv
    calibration.mp4  attention_sallama|merak|selam|heyecan.mp4
    check/   kontrol kareleri (sol = moving, sağ = static)
    tests/   jest testleri (world_*.mp4/png, world_metrics.txt; v1: metrics.txt)
```

## Komutlar (sırayla)

```bash
# 1) Geçici seslendirme (internet gerekir; iki hikâyede aynı ses ve hız)
uv run --with edge-tts python story/tts.py --story A
uv run --with edge-tts python story/tts.py --story B

# 2) Soru taslağı + 5/5 kontrolü (ses/metin/plan değişince tekrar çalıştır)
uv run python story/make_questions.py --story A
uv run python story/make_questions.py --story B

# 3) Hızlı prova: render yok, düşme ve konum kontrolü (~20 sn)
uv run python story/dry_run.py --story A --condition moving

# 4) Videolar (render ağır: kare başına ~0,25 sn, dördü paralel çalışabilir)
uv run python story/story_render.py --story A --condition moving
uv run python story/story_render.py --story A --condition static
uv run python story/story_render.py --story B --condition moving
uv run python story/story_render.py --story B --condition static

# 5) Ek videolar ve kontrol
uv run python story/make_extras.py
uv run python story/check_outputs.py
```

## Plan dosyası (`story_X_plan.json`)

```json
{"first_set": "S1", "story_object": "bell", "lead_s": 0.3, "min_gap_s": 6.0,
 "world": [{"kind": "cut", "set": "S2", "trigger": "Yol, eski değirmenin", "offset": -1.5},
           {"kind": "obj", "state": "fall", "trigger": "çarpıp çimlere", "offset": -0.2}],
 "gestures": [{"gesture": "giris", "at": 0.0},
              {"gesture": "etrafa_bakma", "trigger": "etrafına bakındı"},
              {"gesture": "bak_ve_salla", "robot": "friend", "trigger": "arkadaşına dönüp eğildi", "offset": 1.4}]}
```

- Pıtır jesti, tetikleyici ifadenin ilk kelimesinden `lead_s` (0,3 sn) önce başlar.
  `at` verilirse saniye olarak sabit zamanda başlar. Arkadaş jestleri ve dünya olayları
  için `offset` kullanılır (tetikleyiciye göre saniye).
- **Kurallar:** iki Pıtır jesti arası ≥ 6 sn (ihlal eden jest atlanır, `--strict` ile hata
  verir). Hiçbir jest bir sahne geçişini kesemez (hata). Arkadaş jestleri ≥ 6 sn kuralından
  muaftır, ama yalnızca Pıtır'ın jest anlarına yakın yerleştirilir: böylece "hareketsiz"
  anlarda iki videoda da ekranda hiçbir şey hareket etmez.
- Sahne geçişi: 0,5 sn karar, 0,4 sn siyah (robotlar bu sırada yeni sete taşınır),
  0,5 sn açılır.

## Video kuralları

- 1280×720, 30 fps, H.264 + AAC. Video = 1 sn sessizlik + ses + 1 sn sessizlik.
- Her setin kendi sabit kamerası vardır (`cam_S1/S2/S3`), iki koşulda aynıdır.
- Başlangıçta kaydedilmeyen 2 sn ısınma vardır. moving'de Pıtır bu sırada sahnenin
  70 cm gerisinde bekler ve video `giris` ile başlar. static'te yerinde durur.
- Hareket anı penceresi = Pıtır jest başlangıcı −1 sn … +3 sn.
- "Hareketsiz" soru anı, her Pıtır penceresinden VE ekrandaki her hareketten (Pıtır'ın
  tüm jest süresi, arkadaş jesti, sahne geçişi, zilin düşüşü) en az 1 sn uzaktadır.
- Rastgelelik yoktur. Robot düşerse render, robotun adını, jesti ve saniyeyi yazarak durur.

`X_gestures.csv` sütunları: `jest_adi, robot, sahne, baslangic_sn, bitis_sn,
tetikleyici_kelime, tetikleyici_sn, pencere_basi, pencere_sonu`.

- `robot = pitir`: yalnızca moving videoda vardır, pencere sütunları doludur.
- `robot = friend`: arkadaş jestidir, iki videoda da vardır.
- `robot = dunya`: sahne geçişi (`sahne_gecisi_S2`) ya da nesne olayıdır (`nesne_fall`),
  iki videoda da vardır.

## Hikâyeler

İki hikâye aynı iskeleti izler: aynı setler, aynı jestler aynı sırada, aynı tür bilgiler.
Soru cevapları sahnede **görünmez** (sayılar, isimler, tatlar, günler).

| | A: Pıtır ile Gümüş Zil | B: Fındık ile Bakır Fener |
|---|---|---|
| arkadaş / göl / nesne | Bulut / Mavi Göl / gümüş zil | Duman / Gümüş Göl / bakır fener |
| kelime | 319 | 315 |
| TTS süresi | 182,6 sn | 184,2 sn |
| Pıtır jesti / arkadaş jesti | 12 / 2 | 12 / 2 |
| soru dağılımı (TTS) | 5 hareket / 5 hareketsiz | 5 hareket / 5 hareketsiz |

Akış: S1'de Pıtır yuvasına gelir, sincapları ve izleri görür. S2'de arkadaşıyla buluşur,
zil daldan düşer ve Pıtır onu gagasıyla alır. S3'te pikniğe oturup çöreğini gagalar,
gökyüzünde kazları görür.

## Jest kütüphanesi (v2'de yeni olanlar kalın)

| jest | süre | not |
|---|---|---|
| **giris** | 7,5 sn | sahnenin 70 cm gerisinden yürüyerek gelir (vx 0,5 ≈ 18 cm/sn, son 15 cm yavaş), durur, yönünü düzeltir. Ölçülen hata 3 cm / 1,5° |
| **selam_arkadas** | 3,2 sn | kafayı arkadaşa çevirir (yön, robotların konumundan hesaplanır), gövdeyle eğilir |
| **bak_ve_salla** | 3,0 sn | diğer robota bakıp başını sallar (arkadaşın tepkisi) |
| **yemek** | 11 sn | sitstand ile oturur, oturur haldeyken 3 kez gagalar (gaga 146 → 96 mm), kalkar, yönünü düzeltir |
| yerden_alma | 3,6 sn | ground-pick politikası. v2: gaga yere değdiğinde (ölçülen nokta) yerdeki zil gagaya geçer ve set değişene kadar orada kalır (yalnız moving) |
| etrafa_bakma, yere_bakma, yukari_bakma, bas_sallama, heyecan | 2,2–3,6 sn | kafa/gövde jestleri (v1'deki gibi) |
| egilme, kafa_egme, bas_hayir, sasirma, uzgun, donme, oturma, yurume_ileri, dikkat_* | | kütüphanede var; dikkat_* attention kliplerinde |

Ölçülen işaret kuralları `gestures.py` başındadır: `head_pitch +` aşağı, `head_yaw +` robotun
soluna. Velstand gövde z ve yaw komutlarını takip etmez, geri ve yana yürümeye de tepki
vermez. **Gaga:** modelde gaga eklemi yoktur, gaga açma mimiği yapılamaz.

## Neden "Pıtır sürekli yürüsün" yapılmadı

Sürekli yürüme iki deney kuralını bozar. Birincisi, hareket ve hareketsiz anlar ayrımı
(5/5 soru tasarımı): hikâyenin her anı hareket anı olurdu. İkincisi, static koşulunda
robot yürüyemez, bu yüzden iki koşul arasında sahne ve kadraj farklılaşırdı. Bunun
yerine zamanın akışı dünya tarafında, iki koşulda aynı şekilde verilir: üç set, fade
geçişler, sabah → öğle → gün batımı, kayan bulutlar ve dönen değirmen. Pıtır'ın hareketleri
de hikâyenin akışına bağlıdır: giriş, bakınma, selam, zili alma ve piknikte yemek.

## Gerçek ses kaydı gelince

1. Kelime zamanlarını çıkarın (ilk çalıştırmada ~480 MB model indirilir):
   ```bash
   uv run --with faster-whisper python story/align_whisper.py --story A --audio story/stories/kayit_A.wav --out story/stories/kayit_A_words.json
   ```
2. Soru dağılımını yeni zamanlarla kontrol edin:
   ```bash
   uv run python story/make_questions.py --story A --words story/stories/kayit_A_words.json
   ```
3. Videoları yeniden üretin:
   ```bash
   uv run python story/story_render.py --story A --condition moving --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   uv run python story/story_render.py --story A --condition static --audio story/stories/kayit_A.wav --words story/stories/kayit_A_words.json
   ```

Metni değiştirirseniz, plan tetikleyicileri ve soru anchor'ları metinde birebir geçmeli.
Geçmiyorsa betik hangi ifadenin bulunamadığını söyler. Kayıt hızı farklıysa bir jest
sahne geçişiyle çakışabilir. Betik bunu hata ile bildirir, `offset` değerini ayarlayın.
