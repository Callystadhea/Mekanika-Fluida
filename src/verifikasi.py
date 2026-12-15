"""
verifikasi.py
=============
Pemeriksaan model (Bagian 3.5 paper). Skrip ini TIDAK memakai fungsi di
lpg_model.py untuk hitungan "manual", supaya pembandingnya independen:
hitungan manual memakai modul `math` murni, langkah demi langkah.

Pemeriksaan:
  V1  Hitung manual (math murni)  vs  hitung vektor (NumPy/pandas)
  V2  Nilai Tabel 2 paper (dibulatkan)  vs  hitung ulang penuh (galat pembulatan)
  V3  Kasus batas: dP = 0 dan d = 0 harus memberi v = 0, Q = 0
  V4  Konsistensi skala: Q ~ d^2 * sqrt(dP) (rasio dan persentase di paper)
  V5  Kelayakan asumsi tak termampatkan (dP / P_atm kecil)
  V6  Debit volume (L/menit) pada rho asumsi (Bagian 3.7)
  V7  Sensitivitas galat 1% pada d dan dP (Bagian 3.7)
  V8  Monotonisitas: Q naik terhadap d dan dP

Keluaran: output/hasil_verifikasi.txt. Kode keluar 0 jika semua lolos, 1 jika ada gagal.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lpg_model as m  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# Nilai Tabel 2 pada paper (dibulatkan seperti tercetak): (d_mm, dP_kPa) -> (v, mdot_e-5, Q_W)
TABEL2_PAPER = {
    (0.6, 2.0): (42.64, 2.65, 1220.09),
    (0.6, 2.8): (50.45, 3.14, 1443.63),
    (0.6, 3.3): (54.77, 3.41, 1567.23),
    (0.7, 2.0): (42.64, 3.61, 1660.68),
    (0.7, 2.8): (50.45, 4.27, 1964.94),
    (0.7, 3.3): (54.77, 4.64, 2133.18),
    (0.8, 2.0): (42.64, 4.72, 2169.05),
    (0.8, 2.8): (50.45, 5.58, 2566.45),
    (0.8, 3.3): (54.77, 6.06, 2786.19),
}

hasil: list[tuple[str, bool, str]] = []
log: list[str] = []


def cek(nama: str, lolos: bool, rincian: str = "") -> None:
    hasil.append((nama, lolos, rincian))
    log.append(f"[{'LOLOS' if lolos else 'GAGAL'}] {nama}" + (f" - {rincian}" if rincian else ""))


def hitung_manual(d_mm: float, dp_kpa: float, rho: float, lhv: float):
    """Hitungan langkah demi langkah dengan math murni (tanpa NumPy)."""
    d = d_mm / 1000.0
    dp = dp_kpa * 1000.0
    A = math.pi * d * d / 4.0
    v = math.sqrt(2.0 * dp / rho)
    mdot = rho * A * v
    Q = mdot * lhv
    return A, v, mdot, Q


def main() -> int:
    cfg = m.muat_konfigurasi(ROOT / "config.json")
    df = m.hitung_kombinasi(cfg)
    rho, lhv = cfg.rho, cfg.lhv
    # V2 dan V4c membandingkan dengan angka paper, sehingga hanya berlaku untuk parameter bawaan paper.
    bawaan_paper = (cfg.diameter_mm == (0.6, 0.7, 0.8) and cfg.tekanan_kpa == (2.0, 2.8, 3.3)
                    and rho == 2.2 and lhv == 46e6)

    log.append("VERIFIKASI MODEL DAYA KALOR KOMPOR LPG")
    log.append(f"Parameter: rho = {rho} kg/m3, LHV = {lhv:.3e} J/kg\n")

    # ---------------- V1: manual vs vektor ----------------
    log.append("== V1. Hitung manual (math murni) vs hitung vektor (NumPy/pandas) ==")
    maks_galat = 0.0
    for _, r in df.iterrows():
        A, v, mdot, Q = hitung_manual(r.d_mm, r.dP_kPa, rho, lhv)
        for a, b in ((A, r.A_m2), (v, r.v_m_s), (mdot, r.mdot_kg_s), (Q, r.Q_W)):
            maks_galat = max(maks_galat, abs(a - b) / abs(a))
    cek("V1 manual = vektor (9 kombinasi, A, v, m_dot, Q)", maks_galat < 1e-12,
        f"galat relatif maksimum = {maks_galat:.2e}")

    if bawaan_paper:
        # ---------------- V2: Tabel 2 paper vs hitung penuh ----------------
        log.append("\n== V2. Nilai Tabel 2 paper (dibulatkan) vs hitung ulang penuh ==")
        log.append(f"{'d(mm)':>6} {'dP(kPa)':>8} {'Q tabel(W)':>11} {'Q hitung(W)':>12} "
                   f"{'galat Q(%)':>11} {'galat v(%)':>11} {'galat m(%)':>11}")
        g_q, g_v, g_m, lolos_v2 = [], [], [], True
        for _, r in df.iterrows():
            v_t, m_t, q_t = TABEL2_PAPER[(r.d_mm, r.dP_kPa)]
            e_q = abs(q_t - r.Q_W) / r.Q_W * 100
            e_v = abs(v_t - r.v_m_s) / r.v_m_s * 100
            e_m = abs(m_t * 1e-5 - r.mdot_kg_s) / r.mdot_kg_s * 100
            g_q.append(e_q); g_v.append(e_v); g_m.append(e_m)
            # lolos jika selisih <= setengah satuan digit terakhir yang tercetak
            lolos_v2 &= abs(q_t - r.Q_W) <= 0.005 + 1e-9
            lolos_v2 &= abs(v_t - r.v_m_s) <= 0.005 + 1e-9
            lolos_v2 &= abs(m_t * 1e-5 - r.mdot_kg_s) <= 0.005e-5 + 1e-12
            log.append(f"{r.d_mm:6.1f} {r.dP_kPa:8.1f} {q_t:11.2f} {r.Q_W:12.4f} "
                       f"{e_q:11.5f} {e_v:11.5f} {e_m:11.4f}")
        log.append(f"Galat maksimum: Q = {max(g_q):.5f}%, v = {max(g_v):.5f}%, m_dot = {max(g_m):.4f}%")
        cek("V2 Tabel 2 paper konsisten dengan hitung ulang (sebatas pembulatan)", lolos_v2,
            f"maks galat Q {max(g_q):.5f}%, v {max(g_v):.5f}%, m_dot {max(g_m):.4f}%")
        cek("V2 galat Q < 0,001% dan galat m_dot < 0,1% (klaim Tabel 3 paper)",
            max(g_q) < 0.001 and max(g_m) < 0.1)

    else:
        log.append("\n== V2. DILEWATI: parameter pada config.json berbeda dari paper ==")

    # ---------------- V3: kasus batas ----------------
    log.append("\n== V3. Kasus batas ==")
    r0 = m.hitung_satu(0.7, 0.0, rho, lhv)
    cek("V3a dP = 0  ->  v = 0 dan Q = 0", r0["v_m_s"] == 0 and r0["Q_W"] == 0)
    r1 = m.hitung_satu(0.0, 2.8, rho, lhv)
    cek("V3b d = 0   ->  A = 0 dan Q = 0", r1["A_m2"] == 0 and r1["Q_W"] == 0)

    # ---------------- V4: konsistensi skala ----------------
    log.append("\n== V4. Konsistensi skala Q ~ d^2 * sqrt(dP) ==")
    d_lo, d_hi = min(cfg.diameter_mm), max(cfg.diameter_mm)
    p_lo, p_hi = min(cfg.tekanan_kpa), max(cfg.tekanan_kpa)
    q = lambda d, p: float(df[(df.d_mm == d) & (df.dP_kPa == p)].Q_W.iloc[0])
    rasio_d, teori_d = q(d_hi, p_lo) / q(d_lo, p_lo), (d_hi / d_lo) ** 2
    rasio_p, teori_p = q(d_lo, p_hi) / q(d_lo, p_lo), math.sqrt(p_hi / p_lo)
    log.append(f"Rasio Q(d {d_hi}/{d_lo}) = {rasio_d:.6f}; teori (d_hi/d_lo)^2 = {teori_d:.6f}")
    log.append(f"Rasio Q(dP {p_hi}/{p_lo}) = {rasio_p:.6f}; teori sqrt(P_hi/P_lo) = {teori_p:.6f}")
    cek("V4a rasio Q terhadap d = (d_hi/d_lo)^2", math.isclose(rasio_d, teori_d, rel_tol=1e-12))
    cek("V4b rasio Q terhadap dP = sqrt(P_hi/P_lo)", math.isclose(rasio_p, teori_p, rel_tol=1e-12))
    sens = m.ringkasan_sensitivitas(df, cfg).set_index("perbandingan").persen
    harapan = {  # angka yang dikutip di paper
        "Luas penampang: d tengah vs d min": 36.11,
        "Luas penampang: d max vs d min": 77.78,
        "Kecepatan: P standar vs P min": 18.32,
        "Kecepatan: P max vs P min": 28.45,
        "Daya kalor: d max vs d min (P konstan)": 77.78,
        "Daya kalor: P max vs P min (d konstan)": 28.45,
        "Daya kalor: P min vs P standar": -15.48,
        "Daya kalor: P max vs P standar": 8.56,
    }
    if bawaan_paper:
        for k, h in harapan.items():
            log.append(f"  {k:<42} hitung {sens[k]:8.3f}%  paper {h:8.2f}%")
        cek("V4c semua persentase di paper (36,11; 77,78; 18,32; 28,45; -15,48; 8,56) cocok",
            all(abs(sens[k] - h) < 0.005 + 1e-9 for k, h in harapan.items()))
    else:
        log.append("V4c dilewati (parameter berbeda dari paper).")

    # ---------------- V5: asumsi tak termampatkan ----------------
    log.append("\n== V5. Asumsi tak termampatkan ==")
    rasio_atm = p_hi / cfg.p_atm_kpa * 100
    log.append(f"dP maksimum / P_atm = {p_hi}/{cfg.p_atm_kpa} = {rasio_atm:.2f}%")
    cek("V5 dP maksimum < 5% dari tekanan atmosfer", rasio_atm < 5.0, f"{rasio_atm:.2f}%")

    # ---------------- V6: debit volume ----------------
    log.append("\n== V6. Debit volume pada rho asumsi (Bagian 3.7) ==")
    q_lpm = df.mdot_kg_s / rho * 1000 * 60  # m3/s -> L/menit
    log.append(f"Debit volume: {q_lpm.min():.3f} - {q_lpm.max():.3f} L/menit")
    if bawaan_paper:
        cek("V6 debit volume sekitar 0,7 - 1,7 L/menit (angka di paper)",
            abs(q_lpm.min() - 0.7) < 0.05 and abs(q_lpm.max() - 1.7) < 0.1,
            f"{q_lpm.min():.2f} - {q_lpm.max():.2f}")
    else:
        cek("V6 debit volume positif dan terhingga", bool(np.all(np.isfinite(q_lpm)) and (q_lpm > 0).all()))

    # ---------------- V7: sensitivitas galat 1% ----------------
    log.append("\n== V7. Sensitivitas galat masukan 1% (Bagian 3.7) ==")
    d0, p0 = 0.7, 2.8
    q0 = m.hitung_satu(d0, p0, rho, lhv)["Q_W"]
    g_d = (m.hitung_satu(d0 * 1.01, p0, rho, lhv)["Q_W"] / q0 - 1) * 100
    g_p = (m.hitung_satu(d0, p0 * 1.01, rho, lhv)["Q_W"] / q0 - 1) * 100
    log.append(f"Galat +1% pada d  -> Q berubah {g_d:.3f}%  (teori ~2%)")
    log.append(f"Galat +1% pada dP -> Q berubah {g_p:.3f}%  (teori ~0,5%)")
    cek("V7 galat 1% d -> ~2% Q dan 1% dP -> ~0,5% Q", abs(g_d - 2.0) < 0.05 and abs(g_p - 0.5) < 0.01)

    # ---------------- V8: monotonisitas ----------------
    log.append("\n== V8. Monotonisitas ==")
    qd, qp = m.kurva_q_terhadap_d(cfg), m.kurva_q_terhadap_p(cfg)
    mono_d = all(np.all(np.diff(qd[c]) > 0) for c in qd.columns if c != "d_mm")
    mono_p = all(np.all(np.diff(qp[c]) > 0) for c in qp.columns if c != "dP_kPa")
    cek("V8 Q naik monoton terhadap d (semua tekanan)", mono_d)
    cek("V8 Q naik monoton terhadap dP (semua diameter)", mono_p)

    # ---------------- ringkasan ----------------
    n_ok = sum(1 for _, ok, _ in hasil if ok)
    log.append(f"\nRINGKASAN: {n_ok}/{len(hasil)} pemeriksaan lolos.")
    log.append("Catatan: verifikasi ini memeriksa ketepatan perhitungan terhadap persamaan yang sama. "
               "Validasi terhadap data eksperimen atau koefisien pelepasan (Cd) belum dilakukan.")

    teks = "\n".join(log)
    out = ROOT / cfg.folder_keluaran
    out.mkdir(parents=True, exist_ok=True)
    (out / "hasil_verifikasi.txt").write_text(teks + "\n", encoding="utf-8")
    print(teks)
    return 0 if n_ok == len(hasil) else 1


if __name__ == "__main__":
    sys.exit(main())
