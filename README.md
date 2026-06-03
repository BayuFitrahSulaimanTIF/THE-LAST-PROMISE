# THE LAST PROMISE

## Deskripsi Project

**The Last Promise** adalah game RPG 2D semi visual novel berbasis Python dan Pygame. Pemain mengendalikan karakter utama bernama Ardan untuk menjelajahi beberapa map, yaitu desa, hutan, sungai, dan goa. Di setiap area, pemain harus melawan monster, mengambil item, menjalankan quest, mengikuti dialog cerita, dan menyelesaikan perjalanan sampai kemenangan akhir.

Project ini memakai asset visual berupa map, karakter, monster, efek serangan, item, loading screen, victory animation, serta asset audio berupa backsound menu/loading, backsound ingame, efek suara senjata, dan sound effect victory.

## Anggota Kelompok

- Qaris Firasya Al-Hannan (079)
- Muhammad Athala Asshidiq (227)
- Alkhalifi Annabil Zikri (199)
- Bayu Fitrah Sulaiman (214)

## Fitur Utama

- Menu utama dengan pilihan **New Game**, **Continue**, **Settings**, dan **Exit**.
- Loading screen sebelum masuk game, lengkap dengan bar loading, persentase, karakter kecil, background, dan backsound menu/loading.
- Backsound menu/loading memakai `weird-johnny-studio-hero-tale_D9MIjhP.mp3`, muncul dari halaman menu utama sampai loading screen selesai, lalu berhenti ketika masuk ingame.
- Backsound ingame memakai `dracin.mp3`, baru muncul setelah loading screen selesai dan tetap menjadi latar suara saat pemain berada di gameplay/dialog ingame.
- Sistem pertarungan menggunakan dua senjata, yaitu pedang dan busur.
- Efek suara pedang memakai `sword-slash-3.mp3` dan tetap berbunyi setiap player menyerang, baik mengenai monster maupun tidak.
- Efek suara busur memakai `arrow-whizz-by-and-impact.mp3` yang sudah dipotong bagian silent awalnya agar langsung berbunyi saat arrow diluncurkan, baik mengenai monster maupun tidak.
- Map petualangan berurutan: desa, hutan, sungai, dan goa.
- Monster yang berbeda seperti goblin, skeleton, mushroom, dan flying eye.
- Sistem item drop seperti daging, panah, dan kristal.
- Inventory untuk menyimpan dan menggunakan item.
- Sistem save dan continue game.
- Pengaturan bahasa Indonesia dan Inggris secara global.
- Victory animation setelah semua monster pada map terakhir berhasil dikalahkan, dilengkapi sound effect `victory-mlbb.mp3` yang diputar saat animasi victory muncul.
- Collision map berbasis mask agar player tidak bisa melewati area tertentu pada map.

## Cara Menjalankan Project

1. Pastikan Python sudah terpasang di komputer.
2. Buka terminal atau command prompt pada folder project.
3. Install library yang dibutuhkan:

```bash
pip install -r requirements.txt
```

4. Jalankan game:

```bash
python main.py
```

Alternatif untuk Windows:

```bash
run_game.bat
```

Alternatif untuk Linux atau macOS:

```bash
bash run_game.sh
```

Kontrol dasar game:

- **WASD / Arrow Key**: Menggerakkan karakter.
- **SHIFT**: Berlari.
- **SPACE**: Menyerang.
- **Q**: Mengganti senjata pedang atau busur jika item panah sudah dimiliki.
- **O**: Membuka atau menutup inventory.
- **1-9**: Memilih atau menggunakan item inventory.
- **E**: Interaksi.
- **F5**: Save game.
- **F9**: Load game.
- **F11**: Fullscreen.
- **ESC**: Pause atau kembali ke menu.

## Penjelasan Implementasi OOP

Project ini sudah menerapkan konsep utama Object Oriented Programming atau OOP, yaitu inheritance, enkapsulasi, abstraksi, dan polymorphism.

**Inheritance** diterapkan ketika class `Player`, `Enemy`, `DropItem`, dan `Projectile` mewarisi class dasar object game. Contohnya terdapat pada file `src/entities.py` dan `src/core/oop.py`. Dengan inheritance, object seperti player, monster, item drop, dan projectile dapat memakai struktur dasar yang sama, tetapi tetap memiliki perilaku masing-masing.

**Enkapsulasi** diterapkan pada atribut penting seperti posisi, HP, energy, dan inventory. Contohnya terdapat pada `HealthMixin`, `EnergyMixin`, dan `InventoryMixin` di file `src/core/oop.py`. Nilai seperti HP dan energy tidak diubah sembarangan, tetapi diatur melalui property getter dan setter agar tetap berada dalam batas yang benar.

**Abstraksi** diterapkan melalui class `AbstractGameObject` pada file `src/core/oop.py`. Class ini menjadi rancangan dasar untuk object game yang harus memiliki method `update()` dan `draw()`. Dengan abstraksi, setiap object game wajib memiliki fungsi update dan render tanpa harus menyamakan isi detail implementasinya.

**Polymorphism** diterapkan ketika berbagai object memiliki method dengan nama yang sama, seperti `update()` dan `draw()`, tetapi cara kerjanya berbeda. Contohnya `Player`, `Enemy`, `DropItem`, dan `Projectile` sama-sama dapat di-update dan digambar, tetapi setiap class memiliki perilaku yang berbeda sesuai fungsinya di dalam game.

## Screenshot Tampilan Program

### Menu Utama

![Menu Utama](docs/screenshots/menu_utama.png)

### Loading Screen

![Loading Screen](docs/screenshots/loading_screen.png)

### Tampilan Ingame

![Tampilan Ingame](docs/screenshots/ingame_desa.png)

### Menu Setting

![Menu Setting](docs/screenshots/menu_settings.png)
"# THE-LAST-PROMISE" 
