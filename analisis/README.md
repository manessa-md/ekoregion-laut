# Skrip delineasi dan penilaian unit ekoregion laut (147 unit)

Skrip ini menghasilkan unit ekoregion laut yang dipakai dalam Laporan Analisis Fungsi dan Kondisi
Unit Ekoregion Laut, beserta skor penilaiannya. Jalankan berurutan dari folder kerja yang sama
(file antara seperti `overlay.gpkg` dan `units_sp.gpkg` ditulis ke folder kerja tersebut):

| Urutan | Skrip | Keluaran |
| --- | --- | --- |
| 1 | `eez.py` | `eez_approx.gpkg`: wilayah analisis 200 mil laut (garis tengah dengan negara tetangga) |
| 2 | `units.py` | `wilayah.gpkg` (20 wilayah perairan dari kawasan IHO) dan `overlay.gpkg` (kelas ekoregion sieve 250 × wilayah) |
| 3 | `units_sp.py` | Unit poligon tunggal: bagian < 1.000 km² digabung ke tetangga dengan batas bersama terpanjang, diutamakan di wilayah yang sama, tanpa pengecualian zona |
| 4 | `units_fix.py` | Menutup celah kecil agar setiap unit satu poligon; `units_sp.gpkg` dan `overlay_u.gpkg` |
| 5 | `stats2.py` | Statistik per unit: oseanografi, kedalaman, terumbu, lamun, kawasan konservasi, ALKI, IKAL, sampah laut |
| 6 | `score.py` | Skor fungsi ekologis, tekanan, sensitivitas, kerentanan, dan arahan indikatif |
| 7 | `export_sp.py` | `out/Unit_Ekoregion_Laut_147unit.gpkg` dan `out/Atribut_Unit_Ekoregion_Laut.csv` |

Prasyarat: Python dengan geopandas, shapely 2, rasterio, scipy; `eez.py` memakai
`npm install world-atlas` di subfolder `npm/` folder kerja. Data masukan diambil dari folder `../data/` repo ini.

Kontrol hasil (sama dengan laporan): 147 unit, luas total 6,01 juta km², unit terkecil S05-BT-K0c 1.017 km²,
median 5.893 km², 1.074 penggabungan poligon; 50 unit bernilai ekologis tinggi; kerentanan 8 tinggi,
31 sedang, 108 rendah; arahan 44 perlindungan (923.418 km²), 6 pemulihan, 2 pengendalian tekanan,
95 pemanfaatan berkelanjutan (4.150.286 km²).

Luas dihitung pada proyeksi luas-sama Collignon (`+proj=collg +lon_0=118`). Geometri di peta web
disederhanakan (mapshaper, 12% titik); gunakan GeoPackage untuk analisis.
