# Atlas Data Ekoregion Laut Indonesia

Peta web interaktif (MapLibre GL) untuk inventaris data vektor kegiatan
**Analisis Fungsi dan Kondisi Unit Ekoregion Laut**.

Lapisan hasil analisis: **Unit Ekoregion Laut (147 unit)** — hasil spasial Laporan Analisis Fungsi dan Kondisi
Unit Ekoregion Laut. Unit disusun dari 20 wilayah perairan × 5 zona kedalaman, satu poligon per unit dengan luas
minimum 1.000 km². Unit dapat diwarnai menurut arahan indikatif, zona kedalaman, regim oseanografi dominan,
nilai ekologis, tekanan, sensitivitas, kerentanan, atau kerangka biogeografi; legenda menampilkan jumlah unit dan
luas per kelas, dan unit dapat dicari menurut kode atau nama. Lapisan pendukungnya: batas 20 wilayah perairan dan
regim oseanografi (6 klaster). Tabel atribut lengkap: [`data/atribut_unit_ekoregion_147.csv`](data/atribut_unit_ekoregion_147.csv);
skrip delineasi dan penilaian: [`analisis/`](analisis/).

Lapisan dasar: **Ekoregion Laut** hasil pengolahan (grid 250 m, masker darat FABDEM) dalam tiga versi —
sieve 250 km² (75 kelas), sieve 100 km² (77 kelas), dan asli (83 kelas) — dapat diwarnai menurut kelas,
zona kedalaman, status trofik, atau kelas arus. Raster dipoligonkan lalu disederhanakan untuk tampilan web.

Lapisan pendukung: Nama Laut IHO, Batas Laut NKRI, Batimetri Indonesia (BIG), Padang Lamun (KKP 2018),
Terumbu Karang KBA 250K (KLH), Terumbu Karang 1 & 2 (KKP), Indeks Kualitas Air Laut (KLH),
Pantauan Sampah Laut 2020 (KLH), Perikanan Tangkap WPP-RI 571 (KKP), Zonasi Kawasan Konservasi Perairan (KKP).

Catatan: geometri disederhanakan (mapshaper) untuk tampilan web; poligon lamun dan terumbu karang
digabung per lokasi/sumber/tahun atau per kelas. Gunakan data asli untuk analisis.
