# Hikâye A — soru taslağı

Otomatik üretildi (`story/make_questions.py`). Kaynak: `story_A_questions.json`. Zamanlar **videonun** zaman çizgisine göredir (baştaki 1 sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.

**Dağılım:** 5 hareket anı / 5 hareketsiz an

### 1. Tosbağa Teyze'ye göre dün gece kaç kurbağa şarkı söylemişti?

- A) Bir
- B) İki  ✔
- C) Üç
- D) Beş

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **22.9–23.7 sn** ("iki kurbağanın") · en yakın hareket: `yukari_bakma`, 3.6 sn uzakta

### 2. Pıtır etrafına bakındığında kaç sincap gördü?

- A) Dört
- B) Beş
- C) Altı  ✔
- D) Sekiz

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **34.3–35.2 sn** ("altı sincap") · `etrafa_bakma` jesti penceresinde

### 3. Pıtır'ın çamurda gördüğü izler kaç parmaklıydı?

- A) Üç  ✔
- B) İki
- C) Dört
- D) Beş

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **49.3–50.2 sn** ("üç parmaklı") · `yere_bakma` jesti penceresinde

### 4. Bulut, Pıtır'a ne getirmişti?

- A) Kırmızı bir yaprak
- B) Beyaz bir taş
- C) Mavi bir kurdele
- D) Sarı bir tüy  ✔

Doğru cevap: **D** · Tür: **hareket** · Geçtiği an: **76.5–77.1 sn** ("sarı bir tüy") · `selam_arkadas` jesti penceresinde

### 5. Bulut'un kaç kardeşi vardı?

- A) İki
- B) Dört  ✔
- C) Üç
- D) Altı

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **85.0–86.0 sn** ("dört kardeşiyle") · en yakın hareket: `bak_ve_salla (arkadas)`, 6.4 sn uzakta

### 6. Zilin sesi Bulut'a hangi şarkıyı hatırlatıyordu?

- A) Rüzgâr şarkısını
- B) Ninni şarkısını
- C) Yağmur şarkısını  ✔
- D) Kar şarkısını

Doğru cevap: **C** · Tür: **hareketsiz** · Geçtiği an: **117.9–119.0 sn** ("yağmur şarkısına") · en yakın hareket: `yerden_alma`, 5.0 sn uzakta

### 7. Pıtır piknikte ne yedi?

- A) Ballı çörek  ✔
- B) Peynirli poğaça
- C) Elmalı turta
- D) Fındıklı bisküvi

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **136.0–136.8 sn** ("ballı çöreğini") · `yemek` jesti penceresinde

### 8. Bulut pikniğe ne getirmişti?

- A) Çikolatalı kek
- B) Havuçlu kek
- C) Limonlu kek
- D) Üzümlü kek  ✔

Doğru cevap: **D** · Tür: **hareketsiz** · Geçtiği an: **148.8–149.5 sn** ("üzümlü kek") · en yakın hareket: `yemek`, 2.9 sn uzakta

### 9. Güneş batarken gökyüzünde kaç yaban kazı vardı?

- A) Yedi
- B) Dokuz  ✔
- C) On iki
- D) Beş

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **157.7–158.6 sn** ("dokuz yaban kazı") · `yukari_bakma` jesti penceresinde

### 10. İki arkadaş bir sonraki pikniği hangi gün yapacaktı?

- A) Cumartesi
- B) Çarşamba
- C) Pazartesi  ✔
- D) Perşembe

Doğru cevap: **C** · Tür: **hareketsiz** · Geçtiği an: **176.6–177.5 sn** ("pazartesi günü") · en yakın hareket: `heyecan`, 4.0 sn uzakta

## Zaman çizelgesi

Pıtır jestleri yalnızca *hareketli* videoda; arkadaş jestleri ve sahne olayları **iki videoda da** var.

| olay | robot | başlangıç | bitiş | pencere | tetikleyici |
|---|---|---|---|---|---|
| giris | pitir | 0.0 | 7.5 | -1.0–3.0 | (video basi) |
| yukari_bakma | pitir | 16.3 | 19.3 | 15.3–19.3 | derin bir nefes |
| etrafa_bakma | pitir | 32.8 | 36.4 | 31.8–35.8 | etrafına bakındı |
| yere_bakma | pitir | 47.6 | 50.6 | 46.6–50.6 | yere baktı |
| bas_sallama | pitir | 60.5 | 62.7 | 59.5–63.5 | Merakına yenildi |
| sahne geçişi → S2 | dünya | 63.8 | 65.2 | — | Yol, eski değirmenin |
| selam_arkadas | pitir | 73.9 | 77.1 | 72.9–76.9 | arkadaşına dönüp eğildi |
| bak_ve_salla | friend | 75.6 | 78.6 | — | arkadaşına dönüp eğildi |
| yukari_bakma | pitir | 94.8 | 97.8 | 93.8–97.8 | yukarı baktı |
| nesne: fall | dünya | 102.2 | 102.2 | — | çarpıp çimlere |
| yerden_alma | pitir | 109.4 | 113.0 | 108.4–112.4 | eğilip zili |
| bas_sallama | pitir | 125.0 | 127.2 | 124.0–128.0 | başını salladı |
| sahne geçişi → S3 | dünya | 128.3 | 129.7 | — | Akşamüstü göl kıyısına |
| yemek | pitir | 134.9 | 145.9 | 133.9–137.9 | oturdu |
| bak_ve_salla | friend | 139.7 | 142.7 | — | oturdu |
| yukari_bakma | pitir | 155.7 | 158.7 | 154.7–158.7 | yukarı baktı |
| heyecan | pitir | 169.7 | 172.1 | 168.7–172.7 | heyecanla kıpırdandı |
