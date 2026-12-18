# Hikâye B — soru taslağı

Otomatik üretildi (`story/make_questions.py`). Kaynak: `story_B_questions.json`. Zamanlar **videonun** zaman çizgisine göredir (baştaki 1 sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.

**Dağılım:** 5 hareket anı / 5 hareketsiz an

### 1. Kirpi Dede'ye göre dün gece kaç balık dans etmişti?

- A) İki  ✔
- B) Üç
- C) Dört
- D) Bir

Doğru cevap: **A** · Tür: **hareketsiz** · Geçtiği an: **22.9–23.5 sn** ("iki balığın") · en yakın hareket: `yukari_bakma`, 3.3 sn uzakta

### 2. Fındık etrafına bakındığında kaç serçe gördü?

- A) Beş
- B) Yedi  ✔
- C) Dokuz
- D) Üç

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **34.0–34.7 sn** ("yedi serçe") · `etrafa_bakma` jesti penceresinde

### 3. Fındık'ın kumda gördüğü izler kaç parmaklıydı?

- A) Üç
- B) İki
- C) Dört  ✔
- D) Altı

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **49.1–50.0 sn** ("dört parmaklı") · `yere_bakma` jesti penceresinde

### 4. Duman, Fındık'a ne getirmişti?

- A) Mavi bir düğme  ✔
- B) Yeşil bir boncuk
- C) Pembe bir çiçek
- D) Gri bir tüy

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **77.1–77.9 sn** ("mavi bir düğme") · `selam_arkadas` jesti penceresinde

### 5. Duman'ın kaç kardeşi vardı?

- A) Beş
- B) İki
- C) Dört
- D) Üç  ✔

Doğru cevap: **D** · Tür: **hareketsiz** · Geçtiği an: **86.2–87.1 sn** ("üç kardeşiyle") · en yakın hareket: `bak_ve_salla (arkadas)`, 7.0 sn uzakta

### 6. Fenerin üstünde ne yazıyordu?

- A) Bir yıldız masalı
- B) Bir ay bilmecesi  ✔
- C) Bir güneş şiiri
- D) Bir orman şarkısı

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **120.4–121.2 sn** ("ay bilmecesi") · en yakın hareket: `bas_sallama`, 5.2 sn uzakta

### 7. Fındık piknikte ne yedi?

- A) Susamlı simit
- B) Kayısılı turta
- C) Cevizli çörek  ✔
- D) Muzlu kurabiye

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **138.6–139.5 sn** ("cevizli çöreğini") · `yemek` jesti penceresinde

### 8. Duman pikniğe ne getirmişti?

- A) Fıstıklı kek  ✔
- B) Vişneli kek
- C) Tarçınlı kek
- D) Bademli kek

Doğru cevap: **A** · Tür: **hareketsiz** · Geçtiği an: **151.4–152.1 sn** ("fıstıklı kek") · en yakın hareket: `yemek`, 2.9 sn uzakta

### 9. Güneş batarken gökyüzünde kaç turna vardı?

- A) Altı
- B) On
- C) Sekiz  ✔
- D) Dört

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **160.4–161.1 sn** ("sekiz turna") · `yukari_bakma` jesti penceresinde

### 10. İki arkadaş bir sonraki pikniği ne zaman yapacaktı?

- A) Salı akşamı
- B) Pazar öğlesi
- C) Perşembe sabahı
- D) Cuma sabahı  ✔

Doğru cevap: **D** · Tür: **hareketsiz** · Geçtiği an: **178.5–179.2 sn** ("cuma sabahı") · en yakın hareket: `heyecan`, 3.9 sn uzakta

## Zaman çizelgesi

Pıtır jestleri yalnızca *hareketli* videoda; arkadaş jestleri ve sahne olayları **iki videoda da** var.

| olay | robot | başlangıç | bitiş | pencere | tetikleyici |
|---|---|---|---|---|---|
| giris | pitir | 0.0 | 7.5 | -1.0–3.0 | (video basi) |
| yukari_bakma | pitir | 16.6 | 19.6 | 15.6–19.6 | derin bir nefes |
| etrafa_bakma | pitir | 32.4 | 36.0 | 31.4–35.4 | etrafına bakındı |
| yere_bakma | pitir | 47.4 | 50.4 | 46.4–50.4 | yere baktı |
| bas_sallama | pitir | 60.9 | 63.1 | 59.9–63.9 | Merakına yenildi |
| sahne geçişi → S2 | dünya | 64.3 | 65.7 | — | Yol, eski değirmenin |
| selam_arkadas | pitir | 74.4 | 77.6 | 73.4–77.4 | arkadaşına dönüp eğildi |
| bak_ve_salla | friend | 76.1 | 79.1 | — | arkadaşına dönüp eğildi |
| yukari_bakma | pitir | 96.4 | 99.4 | 95.4–99.4 | yukarı baktı |
| nesne: fall | dünya | 103.9 | 103.9 | — | çarpıp çimlere |
| yerden_alma | pitir | 111.2 | 114.8 | 110.2–114.2 | eğilip feneri |
| bas_sallama | pitir | 127.4 | 129.6 | 126.4–130.4 | başını salladı |
| sahne geçişi → S3 | dünya | 130.8 | 132.2 | — | Akşamüstü göl kıyısına |
| yemek | pitir | 137.5 | 148.5 | 136.5–140.5 | oturdu |
| bak_ve_salla | friend | 142.3 | 145.3 | — | oturdu |
| yukari_bakma | pitir | 158.4 | 161.4 | 157.4–161.4 | yukarı baktı |
| heyecan | pitir | 171.6 | 174.0 | 170.6–174.6 | heyecanla kıpırdandı |
