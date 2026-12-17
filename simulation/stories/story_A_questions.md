# Hikâye A — soru taslağı

Otomatik üretildi (`story/make_questions.py`). Kaynak: `story_A_questions.json`. Zamanlar **videonun** zaman çizgisine göredir (baştaki 1 sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.

**Dağılım:** 5 hareket anı / 5 hareketsiz an

### 1. Pıtır etrafına bakındığında solunda ne vardı?

- A) Yaşlı bir söğüt  ✔
- B) Uzun sazlar
- C) Bir değirmen
- D) Bir kestane ağacı

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **31.8–32.7 sn** ("yaşlı bir söğüt") · `etrafa_bakma` jesti penceresinde

### 2. Pıtır'ın öne eğilerek selamladığı kurbağanın adı neydi?

- A) Yeşil Pati
- B) Kara Bıyık  ✔
- C) Koca Göz
- D) Bay Vırak

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **53.7–54.6 sn** ("Kara Bıyık adlı") · `egilme` jesti penceresinde

### 3. Pıtır yere baktığında çamurda nasıl izler gördü?

- A) İki parmaklı
- B) Dört parmaklı
- C) Üç parmaklı  ✔
- D) Beş parmaklı

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **67.4–68.2 sn** ("üç parmaklı") · `yere_bakma` jesti penceresinde

### 4. Pıtır gümüş zili ağacın neresinde gördü?

- A) Bir kovukta
- B) Kökünün dibinde
- C) Bir kuş yuvasında
- D) En yüksek dalda  ✔

Doğru cevap: **D** · Tür: **hareket** · Geçtiği an: **115.8–116.8 sn** ("en yüksek dalda") · `yukari_bakma` jesti penceresinde

### 5. Pıtır, Şakir'e hangi şarkıyı söyledi?

- A) Yağmur şarkısını  ✔
- B) Rüzgâr şarkısını
- C) Güneş şarkısını
- D) Bir ninniyi

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **139.5–140.6 sn** ("yağmur şarkısını") · `bas_sallama` jesti penceresinde

### 6. Pıtır'ın tüyleri ne renkti?

- A) Kahverengi
- B) Limon sarısı  ✔
- C) Beyaz
- D) Turuncu

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **11.6–12.6 sn** ("limon sarısıydı") · en yakın pencere: `etrafa_bakma`, 16.2 sn uzakta

### 7. Pıtır zilin kaybolduğunu hangi gün fark etti?

- A) Cuma
- B) Pazar
- C) Pazartesi  ✔
- D) Salı

Doğru cevap: **C** · Tür: **hareketsiz** · Geçtiği an: **17.3–18.0 sn** ("pazartesi") · en yakın pencere: `etrafa_bakma`, 10.8 sn uzakta

### 8. Yaşlı kurbağa kaç kış görmüştü?

- A) Doksan dokuz
- B) Yüz
- C) İki yüz
- D) Yüz yirmi  ✔

Doğru cevap: **D** · Tür: **hareketsiz** · Geçtiği an: **44.1–45.0 sn** ("yüz yirmi kış") · en yakın pencere: `egilme`, 6.8 sn uzakta

### 9. Tavşan Pamuk'un kaç kardeşi vardı?

- A) Dört  ✔
- B) Üç
- C) İki
- D) Beş

Doğru cevap: **A** · Tür: **hareketsiz** · Geçtiği an: **80.9–81.7 sn** ("dört kardeşi") · en yakın pencere: `kafa_egme`, 9.1 sn uzakta

### 10. Şarkıyı dinlemeye kaç sincap geldi?

- A) Altı
- B) Yedi  ✔
- C) Beş
- D) Sekiz

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **146.0–146.7 sn** ("yedi sincap") · en yakın pencere: `bas_sallama`, 5.0 sn uzakta

## Jest pencereleri

| jest | başlangıç | bitiş | pencere | tetikleyici |
|---|---|---|---|---|
| etrafa_bakma | 29.9 | 33.5 | 28.9–32.9 | etrafına bakındı |
| egilme | 52.8 | 55.3 | 51.8–55.8 | öne eğilip |
| yere_bakma | 66.2 | 69.2 | 65.2–69.2 | yere baktı |
| kafa_egme | 91.8 | 94.0 | 90.8–94.8 | başını yana eğip |
| yukari_bakma | 114.4 | 117.4 | 113.4–117.4 | yukarı baktı |
| bas_sallama | 138.0 | 140.2 | 137.0–141.0 | başını salladı |
| yerden_alma | 156.1 | 159.7 | 155.1–159.1 | eğilip zili |
| donme | 174.3 | 180.8 | 173.3–177.3 | kendi etrafında döndü |
