# Hikâye B — soru taslağı

Otomatik üretildi (`story/make_questions.py`). Kaynak: `story_B_questions.json`. Zamanlar **videonun** zaman çizgisine göredir (baştaki 1 sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.

**Dağılım:** 5 hareket anı / 5 hareketsiz an

### 1. Fındık etrafına bakındığında solunda ne vardı?

- A) Dikenli böğürtlenler  ✔
- B) Çam kozalakları
- C) Bir köprü
- D) Bir ceviz ağacı

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **32.5–33.8 sn** ("dikenli böğürtlenler") · `etrafa_bakma` jesti penceresinde

### 2. Fındık'ın öne eğilerek selamladığı kirpinin adı neydi?

- A) Koca Diken
- B) Bilge Diken  ✔
- C) Bilge Pati
- D) Yaşlı Dikenli

Doğru cevap: **B** · Tür: **hareket** · Geçtiği an: **56.5–57.6 sn** ("Bilge Diken adlı") · `egilme` jesti penceresinde

### 3. Fındık yere baktığında kumda nasıl izler gördü?

- A) İki parmaklı
- B) Üç parmaklı
- C) Dört parmaklı  ✔
- D) Beş parmaklı

Doğru cevap: **C** · Tür: **hareket** · Geçtiği an: **71.3–72.2 sn** ("dört parmaklı") · `yere_bakma` jesti penceresinde

### 4. Fındık bakır feneri ağacın neresinde gördü?

- A) En yüksek dalda
- B) Kökünün dibinde
- C) Bir kuş yuvasında
- D) Büyük bir kovukta  ✔

Doğru cevap: **D** · Tür: **hareket** · Geçtiği an: **117.7–118.6 sn** ("büyük bir kovukta") · `yukari_bakma` jesti penceresinde

### 5. Fındık, Rıfkı'ya ne hakkında bir bilmece sordu?

- A) Ay  ✔
- B) Güneş
- C) Yıldızlar
- D) Yağmur

Doğru cevap: **A** · Tür: **hareket** · Geçtiği an: **141.2–141.9 sn** ("ay hakkında") · `bas_sallama` jesti penceresinde

### 6. Fındık'ın tüyleri ne renkti?

- A) Limon sarısı
- B) Kahverengi  ✔
- C) Beyaz
- D) Gri

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **12.0–13.0 sn** ("kahverengiydi") · en yakın pencere: `etrafa_bakma`, 16.4 sn uzakta

### 7. Fındık fenerin kaybolduğunu hangi gün fark etti?

- A) Pazartesi
- B) Pazar
- C) Cuma  ✔
- D) Salı

Doğru cevap: **C** · Tür: **hareketsiz** · Geçtiği an: **17.5–17.8 sn** ("cuma") · en yakın pencere: `etrafa_bakma`, 11.6 sn uzakta

### 8. Yaşlı kirpi kaç bahar görmüştü?

- A) Yüz yirmi
- B) Yüz
- C) Elli
- D) Doksan dokuz  ✔

Doğru cevap: **D** · Tür: **hareketsiz** · Geçtiği an: **46.0–47.2 sn** ("doksan dokuz bahar") · en yakın pencere: `egilme`, 7.3 sn uzakta

### 9. Kedi Duman'ın kaç kardeşi vardı?

- A) Üç  ✔
- B) Dört
- C) İki
- D) Beş

Doğru cevap: **A** · Tür: **hareketsiz** · Geçtiği an: **83.5–84.3 sn** ("üç kardeşi") · en yakın pencere: `kafa_egme`, 8.8 sn uzakta

### 10. Bilmeceyi dinlemeye kaç baykuş geldi?

- A) Yedi
- B) Altı  ✔
- C) Beş
- D) Sekiz

Doğru cevap: **B** · Tür: **hareketsiz** · Geçtiği an: **147.5–148.3 sn** ("altı baykuş") · en yakın pencere: `bas_sallama`, 4.8 sn uzakta

## Jest pencereleri

| jest | başlangıç | bitiş | pencere | tetikleyici |
|---|---|---|---|---|
| etrafa_bakma | 30.5 | 34.1 | 29.5–33.5 | etrafına bakındı |
| egilme | 55.5 | 58.0 | 54.5–58.5 | öne eğilip |
| yere_bakma | 70.1 | 73.1 | 69.1–73.1 | yere baktı |
| kafa_egme | 94.1 | 96.3 | 93.1–97.1 | başını yana eğip |
| yukari_bakma | 116.2 | 119.2 | 115.2–119.2 | yukarı baktı |
| bas_sallama | 139.7 | 141.9 | 138.7–142.7 | başını salladı |
| yerden_alma | 157.8 | 161.4 | 156.8–160.8 | eğilip feneri |
| donme | 177.5 | 184.0 | 176.5–180.5 | kendi etrafında döndü |
