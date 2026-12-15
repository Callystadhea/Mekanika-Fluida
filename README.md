# Pengaruh Variasi Diameter Injektor dan Tekanan Regulator terhadap Daya Kalor Kompor LPG

Kode komputasi dan visualisasi untuk pemodelan analitis daya kalor teoretis kompor LPG menggunakan pendekatan mekanika fluida 1D, tunak, tak termampatkan, dan tanpa gesekan.

**Penulis:** Callysta Almira Ramadhea, Hanifah Azka Azalia

## Struktur Proyek

```text
.
├── config.json
├── src/
│   ├── lpg_model.py
│   ├── run_model.py
│   └── verifikasi.py
├── gnuplot/
│   └── plot_all.gp
└── output/
    ├── hasil_perhitungan.csv
    ├── sensitivitas.csv
    ├── hasil_verifikasi.txt
    ├── data_v_vs_P.dat
    ├── data_Q_vs_d.dat
    ├── data_Q_vs_P.dat
    ├── data_kenaikan.dat
    ├── label_gnuplot.gp
    └── grafik/
        ├── gambar1_kecepatan_vs_tekanan.png
        ├── gambar2_daya_vs_diameter.png
        ├── gambar3_daya_vs_tekanan.png
        └── gambar4_perbandingan_kenaikan.png
```

## Prasyarat

- Python 3.10+ (`numpy`, `pandas`)
- Gnuplot (untuk membuat grafik PNG)

Instalasi pustaka Python:

```bash
pip install numpy pandas
```

## Cara Menjalankan

Jalankan seluruh perintah dari folder utama proyek:

1. **Hitung model dan ekspor data ke `output/`**

   ```bash
   python src/run_model.py
   ```

2. **Jalankan verifikasi numerik (V1–V8)**

   ```bash
   python src/verifikasi.py
   ```

3. **Buat grafik Gambar 1–4 ke `output/grafik/`**

   ```bash
   gnuplot gnuplot/plot_all.gp
   ```

## Konfigurasi

Seluruh parameter masukan (diameter injektor, tekanan regulator, massa jenis LPG, LHV, tekanan atmosfer, jumlah titik kurva, dan folder keluaran) diatur melalui `config.json`.
