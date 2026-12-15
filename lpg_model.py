"""
lpg_model.py
============
Model analitis daya kalor kompor LPG (mekanika fluida 1D, tunak, tak
termampatkan, tanpa gesekan).

Empat persamaan berantai (sesuai paper):
    (1) A      = pi * d**2 / 4          luas penampang injektor   [m^2]
    (2) v      = sqrt(2 * dP / rho)     kecepatan semburan gas    [m/s]
    (3) m_dot  = rho * A * v            laju aliran massa         [kg/s]
    (4) Q      = m_dot * LHV            daya kalor teoretis       [W]

Semua fungsi menerima skalar maupun array NumPy (vektorisasi), dan seluruh
masukan HARUS dalam satuan SI (m, Pa, kg/m^3, J/kg).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Fungsi fisika (satu fungsi = satu persamaan)
# ---------------------------------------------------------------------------


def luas_penampang(d_m):
    """Persamaan (1): luas lubang injektor berbentuk lingkaran [m^2]."""
    return np.pi * np.asarray(d_m, dtype=float) ** 2 / 4.0


def kecepatan_semburan(dp_pa, rho):
    """Persamaan (2): kecepatan semburan dari Bernoulli [m/s]."""
    return np.sqrt(2.0 * np.asarray(dp_pa, dtype=float) / rho)


def laju_aliran_massa(rho, luas, kecepatan):
    """Persamaan (3): laju aliran massa [kg/s]."""
    return rho * luas * kecepatan


def daya_kalor(m_dot, lhv):
    """Persamaan (4): daya kalor teoretis [W]."""
    return m_dot * lhv


# ---------------------------------------------------------------------------
# Konfigurasi
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Konfigurasi:
    diameter_mm: tuple
    tekanan_kpa: tuple
    rho: float
    lhv: float
    p_atm_kpa: float
    n_kurva: int
    folder_keluaran: str


def muat_konfigurasi(path: str | Path) -> Konfigurasi:
    """Baca config.json lalu validasi sederhana."""
    with open(path, encoding="utf-8") as f:
        c = json.load(f)
    cfg = Konfigurasi(
        diameter_mm=tuple(float(x) for x in c["diameter_injektor_mm"]),
        tekanan_kpa=tuple(float(x) for x in c["tekanan_regulator_kpa"]),
        rho=float(c["massa_jenis_lpg_kg_m3"]),
        lhv=float(c["lhv_j_per_kg"]),
        p_atm_kpa=float(c["tekanan_atmosfer_kpa"]),
        n_kurva=int(c["jumlah_titik_kurva"]),
        folder_keluaran=str(c["folder_keluaran"]),
    )
    if min(cfg.diameter_mm) <= 0 or min(cfg.tekanan_kpa) < 0:
        raise ValueError("Diameter harus > 0 dan tekanan harus >= 0.")
    if cfg.rho <= 0 or cfg.lhv <= 0:
        raise ValueError("Massa jenis dan LHV harus > 0.")
    return cfg


# ---------------------------------------------------------------------------
# Perhitungan berantai
# ---------------------------------------------------------------------------


def hitung_satu(d_mm: float, dp_kpa: float, rho: float, lhv: float) -> dict:
    """Hitung rantai (1)-(4) untuk satu pasangan (d, dP). Input mm dan kPa."""
    d_m = d_mm * 1e-3  # mm -> m
    dp_pa = dp_kpa * 1e3  # kPa -> Pa
    A = float(luas_penampang(d_m))
    v = float(kecepatan_semburan(dp_pa, rho))
    m = float(laju_aliran_massa(rho, A, v))
    Q = float(daya_kalor(m, lhv))
    return {
        "d_mm": d_mm,
        "A_m2": A,
        "dP_kPa": dp_kpa,
        "v_m_s": v,
        "mdot_kg_s": m,
        "Q_W": Q,
        "Q_kW": Q / 1e3,
    }


def hitung_kombinasi(cfg: Konfigurasi) -> pd.DataFrame:
    """Semua kombinasi (d, dP): 3 x 3 = 9 baris untuk konfigurasi bawaan."""
    baris = [
        hitung_satu(d, p, cfg.rho, cfg.lhv)
        for d in cfg.diameter_mm
        for p in cfg.tekanan_kpa
    ]
    return pd.DataFrame(baris)


def kurva_q_terhadap_d(cfg: Konfigurasi) -> pd.DataFrame:
    """Kurva halus Q(d) untuk tiap tekanan (bahan Gambar 2)."""
    d = np.linspace(min(cfg.diameter_mm), max(cfg.diameter_mm), cfg.n_kurva)
    out = {"d_mm": d}
    for p in cfg.tekanan_kpa:
        A = luas_penampang(d * 1e-3)
        v = kecepatan_semburan(p * 1e3, cfg.rho)
        out[f"Q_kW_dP{p}"] = daya_kalor(laju_aliran_massa(cfg.rho, A, v), cfg.lhv) / 1e3
    return pd.DataFrame(out)


def kurva_q_terhadap_p(cfg: Konfigurasi) -> pd.DataFrame:
    """Kurva halus Q(dP) untuk tiap diameter (bahan Gambar 3)."""
    p = np.linspace(min(cfg.tekanan_kpa), max(cfg.tekanan_kpa), cfg.n_kurva)
    out = {"dP_kPa": p}
    for d in cfg.diameter_mm:
        A = luas_penampang(d * 1e-3)
        v = kecepatan_semburan(p * 1e3, cfg.rho)
        out[f"Q_kW_d{d}"] = daya_kalor(laju_aliran_massa(cfg.rho, A, v), cfg.lhv) / 1e3
    return pd.DataFrame(out)


def kurva_v_terhadap_p(cfg: Konfigurasi) -> pd.DataFrame:
    """Kurva halus v(dP) (bahan Gambar 1)."""
    p = np.linspace(min(cfg.tekanan_kpa), max(cfg.tekanan_kpa), cfg.n_kurva)
    return pd.DataFrame({"dP_kPa": p, "v_m_s": kecepatan_semburan(p * 1e3, cfg.rho)})


def ringkasan_sensitivitas(df: pd.DataFrame, cfg: Konfigurasi) -> pd.DataFrame:
    """
    Persentase kenaikan yang dikutip di paper (Bagian 3.2 dan 3.4).
    Dihitung dari data hasil, bukan dari rumus proporsionalitas, supaya
    dapat dibandingkan dengan verifikasi.
    """
    d_min, d_max = min(cfg.diameter_mm), max(cfg.diameter_mm)
    p_min, p_max = min(cfg.tekanan_kpa), max(cfg.tekanan_kpa)
    p_std = 2.8 if 2.8 in cfg.tekanan_kpa else cfg.tekanan_kpa[len(cfg.tekanan_kpa) // 2]

    def q(d, p):
        s = df[(df.d_mm == d) & (df.dP_kPa == p)]
        return float(s.Q_W.iloc[0])

    def v(p):
        return float(df[df.dP_kPa == p].v_m_s.iloc[0])

    d_tengah = cfg.diameter_mm[len(cfg.diameter_mm) // 2]
    A = lambda d: float(df[df.d_mm == d].A_m2.iloc[0])

    baris = [
        ("Luas penampang: d tengah vs d min", 100 * (A(d_tengah) / A(d_min) - 1)),
        ("Luas penampang: d max vs d min", 100 * (A(d_max) / A(d_min) - 1)),
        ("Kecepatan: P standar vs P min", 100 * (v(p_std) / v(p_min) - 1)),
        ("Kecepatan: P max vs P min", 100 * (v(p_max) / v(p_min) - 1)),
        ("Daya kalor: d max vs d min (P konstan)", 100 * (q(d_max, p_min) / q(d_min, p_min) - 1)),
        ("Daya kalor: P max vs P min (d konstan)", 100 * (q(d_min, p_max) / q(d_min, p_min) - 1)),
        ("Daya kalor: P min vs P standar", 100 * (q(d_min, p_min) / q(d_min, p_std) - 1)),
        ("Daya kalor: P max vs P standar", 100 * (q(d_min, p_max) / q(d_min, p_std) - 1)),
    ]
    return pd.DataFrame(baris, columns=["perbandingan", "persen"])
