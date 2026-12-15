"""
run_model.py
============
Menjalankan perhitungan lengkap dan menulis semua keluaran ke folder output/.

Pemakaian (dari folder utama proyek):
    python src/run_model.py                  # memakai config.json
    python src/run_model.py config_lain.json # memakai berkas konfigurasi lain

Keluaran:
    output/hasil_perhitungan.csv   Tabel 2 di paper (9 kombinasi)
    output/sensitivitas.csv        persentase kenaikan (Bagian 3.2 dan 3.4)
    output/data_v_vs_P.dat         bahan Gambar 1 (Gnuplot)
    output/data_Q_vs_d.dat         bahan Gambar 2 (Gnuplot)
    output/data_Q_vs_P.dat         bahan Gambar 3 (Gnuplot)
    output/data_kenaikan.dat       bahan Gambar 4 (Gnuplot)
    output/label_gnuplot.gp        label legenda yang mengikuti config.json
    output/grafik/                 folder tujuan grafik PNG (diisi oleh Gnuplot)
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lpg_model as m  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def koma(x: float, nd: int = 1) -> str:
    """Format angka dengan koma desimal (gaya penulisan paper)."""
    return f"{x:.{nd}f}".replace(".", ",")


def tulis_dat(df: pd.DataFrame, path: Path, header: str) -> None:
    """Tulis berkas data yang dibaca Gnuplot (kolom dipisah spasi)."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {header}\n")
        df.to_csv(f, sep=" ", index=False, header=False, float_format="%.8g")


def main() -> pd.DataFrame:
    cfg_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "config.json"
    cfg = m.muat_konfigurasi(cfg_path)
    out = ROOT / cfg.folder_keluaran
    out.mkdir(parents=True, exist_ok=True)
    (out / "grafik").mkdir(exist_ok=True)  # tujuan berkas PNG dari Gnuplot

    # 1) Perhitungan utama (Tabel 2)
    df = m.hitung_kombinasi(cfg)
    df.to_csv(out / "hasil_perhitungan.csv", index=False, float_format="%.10g")

    # 2) Ringkasan sensitivitas
    sens = m.ringkasan_sensitivitas(df, cfg)
    sens.to_csv(out / "sensitivitas.csv", index=False, float_format="%.4f")

    # 3) Data untuk Gnuplot
    v_p = m.kurva_v_terhadap_p(cfg)
    q_d = m.kurva_q_terhadap_d(cfg)
    q_p = m.kurva_q_terhadap_p(cfg)
    tulis_dat(v_p, out / "data_v_vs_P.dat", "dP_kPa  v_m_s")
    tulis_dat(q_d, out / "data_Q_vs_d.dat", "d_mm  Q_kW (satu kolom per tekanan)")
    tulis_dat(q_p, out / "data_Q_vs_P.dat", "dP_kPa  Q_kW (satu kolom per diameter)")

    d_lo, d_hi = min(cfg.diameter_mm), max(cfg.diameter_mm)
    p_lo, p_hi = min(cfg.tekanan_kpa), max(cfg.tekanan_kpa)
    kenaikan = sens.set_index("perbandingan").persen
    bar = pd.DataFrame(
        {
            "label": [
                f'"d: {koma(d_lo)} ke {koma(d_hi)} mm"',
                f'"ΔP: {koma(p_lo)} ke {koma(p_hi)} kPa"',
            ],
            "persen": [
                kenaikan["Daya kalor: d max vs d min (P konstan)"],
                kenaikan["Daya kalor: P max vs P min (d konstan)"],
            ],
        }
    )
    with open(out / "data_kenaikan.dat", "w", encoding="utf-8") as f:
        f.write("# label  kenaikan_daya_kalor_persen\n")
        for _, r in bar.iterrows():
            f.write(f"{r.label} {r.persen:.6g}\n")

    # 4) Label legenda Gnuplot (mengikuti config.json)
    with open(out / "label_gnuplot.gp", "w", encoding="utf-8") as f:
        f.write("# Dihasilkan otomatis oleh run_model.py - jangan diedit manual\n")
        for i, p in enumerate(cfg.tekanan_kpa, start=1):
            f.write(f'lab_p{i} = "ΔP = {koma(p)} kPa"\n')
        for i, d in enumerate(cfg.diameter_mm, start=1):
            f.write(f'lab_d{i} = "d = {koma(d)} mm"\n')
        f.write(f"n_p = {len(cfg.tekanan_kpa)}\nn_d = {len(cfg.diameter_mm)}\n")

    # 5) Cetak ringkas ke layar
    pd.set_option("display.width", 140)
    print("Tabel hasil perhitungan (nilai penuh, belum dibulatkan):")
    tampil = df.copy()
    tampil["A_m2"] = tampil["A_m2"].map(lambda x: f"{x:.4e}")
    tampil["mdot_kg_s"] = tampil["mdot_kg_s"].map(lambda x: f"{x:.4e}")
    print(tampil.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print("\nSensitivitas:")
    print(sens.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print(f"\nBerkas keluaran ditulis ke: {out}")
    return df


if __name__ == "__main__":
    main()
