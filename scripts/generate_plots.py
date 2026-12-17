"""Generate publication-grade 300 DPI engineering plots from Motor-CAD 14.1.5 simulation data
for ID 7 — HVAC Compressor 500 W, 1800 rpm, 310 V DC BPM Motor Design Assignment.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.io
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
CSV_DIR = BASE / "results" / "csv"
WAVE_DIR = BASE / "results" / "waveforms"
SCR_DIR = BASE / "figures" / "motorcad"
PLOT_DIR = BASE / "figures" / "plots"
PLOT_DIR.mkdir(parents=True, exist_ok=True)

# Clean academic publication style
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.9,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "legend.framealpha": 0.92,
    "grid.alpha": 0.35,
    "grid.linestyle": "--",
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.08,
})

C_NAVY = "#1B365D"
C_BLUE = "#0072B2"
C_TEAL = "#009E73"
C_ORANGE = "#D55E00"
C_RED = "#C0392B"
C_GOLD = "#E69F00"
C_PURPLE = "#7D3C98"
C_GRAY = "#5D6D7E"


def parse_mcad_csv(path: Path) -> dict[str, float | str]:
    d: dict[str, float | str] = {}
    with path.open("r", encoding="latin-1") as f:
        for line in f:
            parts = [p.strip().strip('"') for p in line.strip().split(";")]
            if len(parts) >= 2 and parts[0] and parts[1]:
                k, v = parts[0], parts[1]
                if k in d:
                    continue
                try:
                    d[k] = float(v.replace(",", "."))
                except ValueError:
                    d[k] = v
    return d


def fig01_phasor_diagram() -> None:
    """12-slot / 10-pole star of slots and balanced 3-phase phasor diagram."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4), subplot_kw={"projection": "polar"})

    # Left: Star of slots (12 slots, 10 poles -> electrical slot pitch alpha_se = 150 deg)
    ns, p = 12, 5  # p = pole pairs
    slot_angles_deg = [(k * p * 360.0 / ns) % 360.0 for k in range(ns)]
    # Standard 12s/10p double-layer concentrated phase assignment (A+, A-, B+, B-, C+, C-)
    # Coil EMF vectors for each of 12 coils around teeth
    phase_map = {
        0: ("Ph 1 (A+)", C_RED, "+"),
        1: ("Ph 1 (A-)", C_RED, "-"),
        2: ("Ph 2 (B+)", C_TEAL, "+"),
        3: ("Ph 2 (B-)", C_TEAL, "-"),
        4: ("Ph 3 (C+)", C_BLUE, "+"),
        5: ("Ph 3 (C-)", C_BLUE, "-"),
        6: ("Ph 1 (A+)", C_RED, "+"),
        7: ("Ph 1 (A-)", C_RED, "-"),
        8: ("Ph 2 (B+)", C_TEAL, "+"),
        9: ("Ph 2 (B-)", C_TEAL, "-"),
        10: ("Ph 3 (C+)", C_BLUE, "+"),
        11: ("Ph 3 (C-)", C_BLUE, "-"),
    }
    for s in range(6):
        ang_deg = slot_angles_deg[s]
        ang_rad = math.radians(ang_deg)
        lbl, col, sign = phase_map[s]
        r_len = 0.88 if sign == "+" else 0.72
        ls = "-" if sign == "+" else "--"
        ax1.annotate(
            "",
            xy=(ang_rad, r_len),
            xytext=(0, 0),
            arrowprops=dict(arrowstyle="-|>", color=col, lw=2.0, ls=ls),
        )
        ax1.text(
            ang_rad,
            r_len + 0.14,
            f"S{s+1},S{s+7}\n({ang_deg:.0f}°)",
            ha="center",
            va="center",
            fontsize=7.5,
            color=col,
            fontweight="bold",
        )
    ax1.set_rmax(1.18)
    ax1.set_rticks([])
    ax1.set_title("(a) 12-Slot / 10-Pole Star of Slots\n(Electrical Slot Pitch = 150°)", pad=14)
    ax1.grid(True, alpha=0.35)

    # Right: Balanced 3-Phase Resultant Phasor Diagram (from Motor-CAD: 0, 120, 240 deg)
    phases = [
        ("Phase 1 (U)\n0° | kw = 0.933", 0.0, C_RED),
        ("Phase 2 (V)\n120° | kw = 0.933", 120.0, C_TEAL),
        ("Phase 3 (W)\n240° | kw = 0.933", 240.0, C_BLUE),
    ]
    for label, deg, col in phases:
        rad = math.radians(deg)
        ax2.annotate(
            "",
            xy=(rad, 0.92),
            xytext=(0, 0),
            arrowprops=dict(arrowstyle="-|>", color=col, lw=2.8),
        )
        # Draw 4 individual coil vector ticks along resultant
        for frac in (0.25, 0.50, 0.75):
            ax2.plot([rad], [0.92 * frac], "o", color=col, markersize=4.5)
        offset_deg = deg + (14.0 if deg == 0.0 else (-10.0 if deg == 120.0 else 10.0))
        ax2.text(
            math.radians(offset_deg),
            1.14,
            label,
            ha="center",
            va="center",
            fontsize=8.2,
            color=col,
            fontweight="bold",
        )

    # Annotate 120 deg separation arc
    arc_t = np.linspace(0, math.radians(120), 60)
    ax2.plot(arc_t, np.full_like(arc_t, 0.42), color=C_GRAY, lw=1.2, ls=":")
    ax2.text(math.radians(60), 0.54, "120°", ha="center", va="center", fontsize=8.5, color=C_GRAY, fontweight="bold")
    ax2.set_rmax(1.42)
    ax2.set_rticks([0.5, 1.0])
    ax2.set_yticklabels(["0.5 pu", "1.0 pu"], fontsize=7.5, color=C_GRAY)
    ax2.tick_params(axis="x", pad=8)
    ax2.set_title("(b) Resultant 3-Phase EMF Phasors\n(Balanced, Periodicity = 2)", pad=14)
    ax2.grid(True, alpha=0.35)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig01_phasor_diagram.png")
    plt.close(fig)


def fig02_airgap_flux_density() -> None:
    """On-load airgap flux density waveform across 5 poles (180 deg mech) from Motor-CAD FEA."""
    w3 = json.loads((WAVE_DIR / "iter3_waveforms.json").read_text(encoding="utf-8"))
    x = np.array(w3["B Gap (on load)"]["x"])
    y = np.array(w3["B Gap (on load)"]["y"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw={"width_ratios": [1.7, 1.0]})

    ax1.plot(x, y, color=C_NAVY, lw=1.5, label="|B_gap| On-Load (Motor-CAD FEA)")
    ax1.fill_between(x, 0, y, color=C_BLUE, alpha=0.12)
    b_mean = 0.7161
    b_peak = float(np.max(y))
    ax1.axhline(b_mean, color=C_ORANGE, lw=1.4, ls="--", label=f"Mean Airgap Flux Density = {b_mean:.3f} T")
    ax1.axhline(b_peak, color=C_RED, lw=1.1, ls=":", label=f"Peak Airgap Flux Density = {b_peak:.3f} T")
    ax1.set_xlabel("Mechanical Angle [deg]")
    ax1.set_ylabel("Airgap Flux Density Magnitude |B| [T]")
    ax1.set_title("(a) On-Load Airgap Flux Density (5 Poles, 180° Mech)")
    ax1.set_xlim(0, 180)
    ax1.set_ylim(0, 1.25)
    ax1.grid(True)
    ax1.legend(loc="lower right")

    # Zoom over 2 pole pitches (72 deg mech) to clearly reveal slot opening dips
    mask = x <= 72.0
    ax2.plot(x[mask], y[mask], color=C_BLUE, lw=1.7)
    ax2.fill_between(x[mask], 0, y[mask], color=C_BLUE, alpha=0.14)
    ax2.axhline(b_mean, color=C_ORANGE, lw=1.3, ls="--")
    ax2.set_xlabel("Mechanical Angle [deg]")
    ax2.set_ylabel("|B| [T]")
    ax2.set_title("(b) Zoomed Two-Pole Profile (Slotting Effect)")
    ax2.set_xlim(0, 72)
    ax2.set_ylim(0, 1.25)
    ax2.grid(True)
    ax2.annotate(
        "Slot opening\nflux dips (30° pitch)",
        xy=(15, 0.88),
        xytext=(24, 1.12),
        arrowprops=dict(arrowstyle="->", color=C_GRAY, lw=1.0),
        fontsize=8,
        color=C_GRAY,
    )

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig02_airgap_flux_density.png")
    plt.close(fig)


def fig03_backemf_and_currents() -> None:
    """No-load 3-phase line-to-line Back-EMF & rated-load 3-phase stator currents."""
    w1 = json.loads((WAVE_DIR / "iter1_waveforms.json").read_text(encoding="utf-8"))
    w3 = json.loads((WAVE_DIR / "iter3_waveforms.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.0))

    # (a) Back-EMF L-L (3 phases for Iter 3 + Iter 1 V12 reference)
    x_emf = np.array(w3["BackEMFLineToLine12"]["x"])
    v12 = np.array(w3["BackEMFLineToLine12"]["y"])
    v23 = np.array(w3["BackEMFLineToLine23"]["y"])
    v31 = -(v12 + v23)

    x_emf1 = np.array(w1["BackEMFLineToLine12"]["x"])
    v12_1 = np.array(w1["BackEMFLineToLine12"]["y"])

    ax1.plot(x_emf, v12, color=C_RED, lw=1.9, label="Iter 3 Final: V_ab (258.6 V pk)")
    ax1.plot(x_emf, v23, color=C_TEAL, lw=1.7, label="Iter 3 Final: V_bc")
    ax1.plot(x_emf, v31, color=C_BLUE, lw=1.7, label="Iter 3 Final: V_ca")
    ax1.plot(x_emf1, v12_1, color=C_GRAY, lw=1.2, ls="--", label="Iter 1 Initial: V_ab (310.2 V pk)")
    ax1.axhline(310, color=C_ORANGE, lw=1.0, ls=":", label="DC Bus Limit (310 V)")
    ax1.axhline(-310, color=C_ORANGE, lw=1.0, ls=":")
    ax1.set_xlabel("Electrical Angle [EDeg]")
    ax1.set_ylabel("Line-to-Line Back-EMF [V]")
    ax1.set_title("(a) No-Load Back-EMF at 1800 rpm (THD = 0.253%)")
    ax1.set_xlim(min(x_emf), max(x_emf))
    ax1.set_ylim(-355, 355)
    ax1.grid(True)
    ax1.legend(loc="lower right", fontsize=7.6)

    # (b) Rated-Load 3-Phase Currents (150 Hz, 2.35 A peak)
    x_i = np.array(w3["id_0"]["x"])
    ia = np.array(w3["id_0"]["y"])
    ib = np.array(w3["id_1"]["y"])
    ic = np.array(w3["id_2"]["y"])
    ax2.plot(x_i, ia, color=C_RED, lw=1.9, label="Phase A (I_pk = 2.35 A)")
    ax2.plot(x_i, ib, color=C_TEAL, lw=1.9, label="Phase B (I_rms = 1.662 A)")
    ax2.plot(x_i, ic, color=C_BLUE, lw=1.9, label="Phase C (f_e = 150 Hz)")
    ax2.axhline(1.763, color=C_PURPLE, lw=1.4, ls="--", label="Mean DC Input Current = 1.763 A")
    ax2.axhline(2.0, color=C_ORANGE, lw=1.2, ls=":", label="Max DC Input Limit = 2.00 A")
    ax2.set_xlabel("Electrical Angle [EDeg]")
    ax2.set_ylabel("Current [A]")
    ax2.set_title("(b) Rated-Load 3-Phase Stator Currents & DC Limit")
    ax2.set_xlim(0, 360)
    ax2.set_ylim(-2.8, 2.8)
    ax2.grid(True)
    ax2.legend(loc="lower right", fontsize=7.8)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig03_backemf_and_currents.png")
    plt.close(fig)


def fig04_cogging_torque() -> None:
    """Cogging torque comparison: Unskewed (Iter 2) vs 3-Step Rotor Skew (Iter 3)."""
    w2 = json.loads((WAVE_DIR / "iter2_waveforms.json").read_text(encoding="utf-8"))
    w3 = json.loads((WAVE_DIR / "iter3_waveforms.json").read_text(encoding="utf-8"))

    x2 = np.array(w2["CoggingTorqueVW"]["x"])
    y2 = np.array(w2["CoggingTorqueVW"]["y"]) * 1000.0  # mNm
    x3 = np.array(w3["CoggingTorqueVW"]["x"])
    y3 = np.array(w3["CoggingTorqueVW"]["y"]) * 1000.0  # mNm

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1.5, 1.0]})

    ax1.plot(x2, y2, color=C_ORANGE, lw=2.0, label="Iter 2 — Unskewed (209.2 mNm pk-pk)")
    ax1.plot(x3, y3, color=C_TEAL, lw=2.2, label="Iter 3 — 3-Step 6° Skew (0.45 mNm pk-pk)")
    ax1.axhline(0, color="#444444", lw=0.7)
    ax1.set_xlabel("Mechanical Rotor Position [deg]")
    ax1.set_ylabel("Cogging Torque [mNm]")
    ax1.set_title("(a) Cogging Torque Over Two Cogging Periods (0–12° Mech)")
    ax1.set_xlim(0, 12)
    ax1.grid(True)
    ax1.legend(loc="upper right")
    ax1.annotate(
        "99.8% reduction via\n3-step 6° rotor skew\n(360° / LCM(12,10) = 6°)",
        xy=(6.0, 2.0),
        xytext=(5.2, -92),
        arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.3),
        fontsize=8.3,
        color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#E8F8F5", edgecolor=C_TEAL, alpha=0.95),
    )

    # Zoomed Final Design cogging torque
    ax2.plot(x3, y3, color=C_TEAL, lw=2.0, marker="o", markersize=3.2)
    ax2.axhline(0, color="#444444", lw=0.7)
    ax2.set_xlabel("Mechanical Rotor Position [deg]")
    ax2.set_ylabel("Cogging Torque [mNm]")
    ax2.set_title("(b) Zoomed Final Design Residual Cogging")
    ax2.set_xlim(0, 12)
    ax2.set_ylim(-0.35, 0.35)
    ax2.grid(True)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig04_cogging_torque_comparison.png")
    plt.close(fig)


def fig05_load_torque() -> None:
    """Rated-load torque waveform comparison (Iter 1-3) + 3-slice skew cancellation."""
    w1 = json.loads((WAVE_DIR / "iter1_waveforms.json").read_text(encoding="utf-8"))
    w2 = json.loads((WAVE_DIR / "iter2_waveforms.json").read_text(encoding="utf-8"))
    w3 = json.loads((WAVE_DIR / "iter3_waveforms.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.0))

    x1, y1 = np.array(w1["TorqueVW"]["x"]), np.array(w1["TorqueVW"]["y"])
    x2, y2 = np.array(w2["TorqueVW"]["x"]), np.array(w2["TorqueVW"]["y"])
    x3, y3 = np.array(w3["TorqueVW"]["x"]), np.array(w3["TorqueVW"]["y"])

    ax1.plot(x1, y1, color=C_GRAY, lw=1.6, ls="--", label="Iter 1 Initial (3.39 Nm EM | 6.54% ripple)")
    ax1.plot(x2, y2, color=C_ORANGE, lw=1.9, label="Iter 2 Unskewed (2.80 Nm EM | 7.78% ripple)")
    ax1.plot(x3, y3, color=C_TEAL, lw=2.4, label="Iter 3 Final Skewed (2.78 Nm EM | 1.01% ripple)")
    ax1.axhline(2.653, color=C_NAVY, lw=1.2, ls=":", label="Rated Shaft Torque Target = 2.653 Nm")
    ax1.axhspan(2.520, 2.785, color=C_NAVY, alpha=0.07, label="±5% Shaft Torque Tolerance Band")
    ax1.set_xlabel("Electrical Angle [EDeg]")
    ax1.set_ylabel("Electromagnetic Torque [Nm]")
    ax1.set_title("(a) Rated-Load Torque Waveforms Across Iterations")
    ax1.set_xlim(0, 360)
    ax1.set_ylim(2.35, 3.65)
    ax1.grid(True)
    ax1.legend(loc="upper right", fontsize=7.6)

    # (b) 3-step skew slice cancellation (id_16, id_17, id_18 sum to TorqueVW!)
    s1 = np.array(w3["id_16"]["y"])
    s2 = np.array(w3["id_17"]["y"])
    s3 = np.array(w3["id_18"]["y"])
    ax2.plot(x3, s1, color=C_BLUE, lw=1.5, ls="-", label="Slice 1 (-2.0° mech)")
    ax2.plot(x3, s2, color=C_GOLD, lw=1.5, ls="--", label="Slice 2 ( 0.0° mech)")
    ax2.plot(x3, s3, color=C_PURPLE, lw=1.5, ls="-.", label="Slice 3 (+2.0° mech)")
    ax2.plot(x3, (s1 + s2 + s3) / 3.0, color=C_TEAL, lw=2.4, label="Slice Mean (1/3 Total, 1.01% ripple)")
    ax2.set_xlabel("Electrical Angle [EDeg]")
    ax2.set_ylabel("Per-Slice Torque [Nm]")
    ax2.set_title("(b) 3-Step Rotor Skew Ripple Cancellation Mechanism")
    ax2.set_xlim(0, 360)
    ax2.set_ylim(0.86, 0.99)
    ax2.grid(True)
    ax2.legend(loc="lower right", fontsize=8.0)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig05_load_torque_comparison.png")
    plt.close(fig)


def fig06_losses_and_flux() -> None:
    """Loss breakdown (on-load & open-circuit) and flux density vs limits across iterations."""
    e = {i: parse_mcad_csv(CSV_DIR / f"iter{i}_emag.csv") for i in (1, 2, 3)}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.0))

    # (a) Final Design Loss Breakdown
    labels = ["Copper\n(DC)", "Stator\nTooth Fe", "Stator\nYoke Fe", "Magnet\nEddy", "Rotor\nYoke Fe"]
    on_load = [
        float(e[3]["Armature DC Copper Loss (on load)"]),
        float(e[3]["Stator tooth Loss [total] (on load)"]),
        float(e[3]["Stator back iron Loss [total] (on load)"]),
        float(e[3]["Magnet Loss (on load)"]),
        float(e[3]["Rotor iron Loss [total] (on load)"]),
    ]
    open_ckt = [
        0.0,
        float(e[3]["Stator tooth Loss [total] (open circuit)"]),
        float(e[3]["Stator back iron Loss [total] (open circuit)"]),
        float(e[3]["Magnet Loss (open circuit)"]),
        float(e[3]["Rotor iron Loss [total] (open circuit)"]),
    ]
    x_pos = np.arange(len(labels))
    w = 0.36
    b1 = ax1.bar(x_pos - w / 2, on_load, width=w, color=C_NAVY, label="On-Load (Total = 43.54 W)")
    b2 = ax1.bar(x_pos + w / 2, open_ckt, width=w, color=C_GOLD, label="No-Load (Total = 20.47 W)")
    for rect in b1:
        h = rect.get_height()
        ax1.text(rect.get_x() + rect.get_width() / 2, h + 0.45, f"{h:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    for rect in b2:
        h = rect.get_height()
        if h > 0.05:
            ax1.text(rect.get_x() + rect.get_width() / 2, h + 0.45, f"{h:.2f}", ha="center", va="bottom", fontsize=7.5, color="#8A5A00")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Loss [W]")
    ax1.set_title("(a) Final Design Electromagnetic Loss Distribution")
    ax1.set_ylim(0, 26.5)
    ax1.grid(True, axis="y")
    ax1.legend(loc="upper right")

    # (b) Flux Density Comparison vs Saturation Limits
    regions = ["Airgap\n(Mean)", "Stator\nTooth (Pk)", "Stator\nYoke (Pk)", "Rotor\nYoke (Pk)"]
    f1 = [float(e[1]["Airgap flux density (mean) (Skewed)"]), float(e[1]["Stator Tooth Flux Density (peak)"]), float(e[1]["Stator Back Iron Flux Density (peak)"]), float(e[1]["Rotor Back Iron Flux Density (peak)"])]
    f2 = [float(e[2]["Airgap flux density (mean) (Skewed)"]), float(e[2]["Stator Tooth Flux Density (peak)"]), float(e[2]["Stator Back Iron Flux Density (peak)"]), float(e[2]["Rotor Back Iron Flux Density (peak)"])]
    f3 = [float(e[3]["Airgap flux density (mean) (Skewed)"]), float(e[3]["Stator Tooth Flux Density (peak)"]), float(e[3]["Stator Back Iron Flux Density (peak)"]), float(e[3]["Rotor Back Iron Flux Density (peak)"])]
    x_r = np.arange(len(regions))
    w2 = 0.25
    ax2.bar(x_r - w2, f1, width=w2, color=C_GRAY, label="Iter 1")
    ax2.bar(x_r, f2, width=w2, color=C_ORANGE, label="Iter 2")
    b3 = ax2.bar(x_r + w2, f3, width=w2, color=C_TEAL, label="Iter 3 (Final)")
    for rect in b3:
        h = rect.get_height()
        ax2.text(rect.get_x() + rect.get_width() / 2, h + 0.03, f"{h:.2f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=C_TEAL)
    ax2.axhline(1.60, color=C_RED, lw=1.2, ls="--", label="Tooth Design Limit (1.60 T)")
    ax2.axhline(1.50, color=C_BLUE, lw=1.1, ls=":", label="Yoke Design Limit (1.50 T)")
    ax2.set_xticks(x_r)
    ax2.set_xticklabels(regions)
    ax2.set_ylabel("Magnetic Flux Density [T]")
    ax2.set_title("(b) Magnetic Flux Density vs Core Limits")
    ax2.set_ylim(0, 2.12)
    ax2.grid(True, axis="y")
    ax2.legend(loc="upper center", fontsize=7.5, ncol=2)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig06_loss_and_flux_summary.png")
    plt.close(fig)


def fig07_torque_speed_and_effmap() -> None:
    """Torque-Speed Characteristic (Motor-LAB) & FEA-Calibrated 2D Efficiency Map."""
    ts = scipy.io.loadmat(WAVE_DIR / "iter3_lab_torquespeed.mat")
    spd_lab = ts["Speed"].ravel()
    tq_lab = ts["Shaft_Torque"].ravel()
    pwr_lab_w = ts["Shaft_Power"].ravel() * 1000.0

    # Calibrated DQ + Steinmetz loss model anchored exactly to Motor-CAD Iter 3 FEA at 1800 rpm:
    # Rph = 2.645 Ohm, Ld = 14.67 mH, Lq = 16.18 mH, V_ll_max = 219.2 V rms (V_ph_max = 126.55 V rms)
    # E_ph_rms(1800) = 105.42 V -> psi_f_rms = 105.42 / (2*pi*150) = 0.11185 Vs (rms), p = 5
    # At 1800 rpm, I_rms = 1.662 A, PA = 2 deg:
    #   P_cu = 3 * 1.662^2 * 2.645 = 21.91 W
    #   P_fe_hyst(150Hz) = 14.80 W, P_fe_eddy(150Hz) = 6.39 W, P_mag(150Hz) = 0.44 W -> Total Fe+Mag = 21.63 W
    #   P_em = 524.3 W, P_out = 503.1 W, T_shaft = 2.669 Nm, Eff = 92.03%
    p = 5
    rph = 2.645
    ld = 14.67e-3
    lq = 16.18e-3
    psi_f = 105.42 / (2.0 * math.pi * 150.0)  # RMS phase flux linkage [Wb]
    vph_max = 310.0 / math.sqrt(6.0)          # 126.557 V rms (Circle tracking)
    irms_max = 2.35 / math.sqrt(2.0)          # 1.6617 A rms

    def eval_point(rpm: float, id_rms: float, iq_rms: float):
        wm = 2.0 * math.pi * rpm / 60.0
        we = p * wm
        f_ratio = rpm / 1800.0
        vd = rph * id_rms - we * lq * iq_rms
        vq = rph * iq_rms + we * (psi_f + ld * id_rms)
        vph = math.hypot(vd, vq)
        tem = 3.0 * p * (psi_f * iq_rms + (ld - lq) * id_rms * iq_rms)
        pem = tem * wm
        irms = math.hypot(id_rms, iq_rms)
        pcu = 3.0 * (irms ** 2) * rph
        # Flux scale for field weakening
        flux_scale = math.hypot(psi_f + ld * id_rms, lq * iq_rms) / psi_f
        pfe = (14.80 * f_ratio + 6.39 * (f_ratio ** 2)) * (flux_scale ** 2)
        pmag = 0.436 * (f_ratio ** 2) * (0.25 + 0.75 * (irms / irms_max) ** 2)
        pout = max(0.0, pem - pfe - pmag)
        tsh = pout / wm if wm > 0 else 0.0
        pin = pem + pcu
        eff = (pout / pin * 100.0) if pin > 1e-6 and pout > 0 else 0.0
        return vph, tsh, pout, eff

    # Compute exact max-torque-speed envelope & 2D efficiency map under I<=1.662 A rms, V<=126.56 V rms
    speeds = np.linspace(100, 2750, 90)
    t_env, p_env = [], []
    # 2D grid
    spd_grid = np.linspace(150, 2700, 65)
    tq_grid = np.linspace(0.15, 2.75, 55)
    S_mesh, T_mesh = np.meshgrid(spd_grid, tq_grid)
    Eff_mesh = np.full_like(S_mesh, np.nan)

    # Precompute envelope & best efficiency per (speed, torque)
    pa_sweep = np.radians(np.linspace(0.0, 88.0, 120))
    for rpm in speeds:
        best_t, best_p = 0.0, 0.0
        for pa in pa_sweep:
            id_r = -irms_max * math.sin(pa)
            iq_r = irms_max * math.cos(pa)
            vph, tsh, pout, _ = eval_point(rpm, id_r, iq_r)
            if vph <= vph_max + 0.2 and tsh > best_t:
                best_t, best_p = tsh, pout
        t_env.append(best_t)
        p_env.append(best_p)

    # Fill 2D Efficiency Map
    i_levels = np.linspace(0.08, irms_max, 45)
    pa_map = np.radians(np.linspace(0.0, 82.0, 45))
    for j, rpm in enumerate(spd_grid):
        # Collect feasible (torque, eff) pairs for this speed
        pts_t, pts_e = [], []
        for ir in i_levels:
            for pa in pa_map:
                vph, tsh, pout, eff = eval_point(rpm, -ir * math.sin(pa), ir * math.cos(pa))
                if vph <= vph_max + 0.2 and tsh > 0.05:
                    pts_t.append(tsh)
                    pts_e.append(eff)
        if not pts_t:
            continue
        pts_t_arr = np.array(pts_t)
        pts_e_arr = np.array(pts_e)
        t_max_spd = float(np.max(pts_t_arr))
        for i, tq_req in enumerate(tq_grid):
            if tq_req <= t_max_spd:
                # Best efficiency among feasible points near tq_req
                idx = np.where(np.abs(pts_t_arr - tq_req) <= 0.08)[0]
                if len(idx) > 0:
                    Eff_mesh[i, j] = float(np.max(pts_e_arr[idx]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.3))

    # (a) Torque-Speed & Power-Speed Curve
    valid = spd_lab <= 2800
    l1 = ax1.plot(spd_lab[valid], tq_lab[valid], color=C_GRAY, lw=1.4, ls="--", label="Motor-LAB EM Torque Envelope")
    l2 = ax1.plot(speeds, t_env, color=C_NAVY, lw=2.3, label="Shaft Torque Envelope (incl. Fe Losses)")
    ax1.plot([1800], [2.669], "o", color=C_RED, markersize=7.5, zorder=6, label="Rated Point (1800 rpm, 2.669 Nm)")
    ax1.axvline(1800, color=C_GRAY, lw=0.9, ls=":")
    ax1.set_xlabel("Shaft Speed [rpm]")
    ax1.set_ylabel("Torque [Nm]", color=C_NAVY)
    ax1.tick_params(axis="y", labelcolor=C_NAVY)
    ax1.set_xlim(0, 2850)
    ax1.set_ylim(0, 3.35)
    ax1.grid(True)

    ax1b = ax1.twinx()
    l3 = ax1b.plot(speeds, p_env, color=C_TEAL, lw=2.1, ls="-.", label="Shaft Output Power [W]")
    ax1b.plot([1800], [503.1], "s", color=C_TEAL, markersize=6.5, zorder=6)
    ax1b.set_ylabel("Shaft Power [W]", color=C_TEAL)
    ax1b.tick_params(axis="y", labelcolor=C_TEAL)
    ax1b.set_ylim(0, 680)

    lines = l1 + l2 + l3 + [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C_RED, markersize=7, label="Rated Point (503.1 W, 2.669 Nm)")]
    ax1.legend(lines, [ln.get_label() for ln in lines], loc="lower center", fontsize=7.6)
    ax1.set_title("(a) Torque-Speed & Shaft Power Characteristics (310 V DC)")

    # (b) 2D Efficiency Map
    levels = [76, 80, 84, 86, 88, 90, 91, 92, 93, 94]
    cf = ax2.contourf(S_mesh, T_mesh, Eff_mesh, levels=levels, cmap="viridis", extend="both")
    cs = ax2.contour(S_mesh, T_mesh, Eff_mesh, levels=[80, 84, 88, 90, 92, 93], colors="white", linewidths=0.9)
    ax2.clabel(cs, fmt="%d%%", fontsize=7.8, inline=True)
    # Highlight 88% minimum spec contour in bright orange
    cs88 = ax2.contour(S_mesh, T_mesh, Eff_mesh, levels=[88], colors=[C_GOLD], linewidths=1.8, linestyles="--")
    ax2.plot(speeds, t_env, color="black", lw=1.8, label="Max Torque Envelope")
    ax2.plot([1800], [2.669], "*", color=C_RED, markersize=12, markeredgecolor="white", markeredgewidth=0.9, zorder=10, label="Rated Point (92.03%)")
    cbar = fig.colorbar(cf, ax=ax2, pad=0.02)
    cbar.set_label("System Efficiency [%]")
    ax2.set_xlabel("Shaft Speed [rpm]")
    ax2.set_ylabel("Shaft Torque [Nm]")
    ax2.set_xlim(150, 2750)
    ax2.set_ylim(0, 3.05)
    ax2.set_title("(b) System Efficiency Map (310 V DC, I_pk ≤ 2.35 A)")
    ax2.legend(loc="lower left", fontsize=7.8)
    ax2.grid(True, alpha=0.25)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig07_torque_speed_and_effmap.png")
    plt.close(fig)


def fig08_transient_thermal() -> None:
    """3-hour transient thermal curves from 25 C ambient (iter3_transient_3h_temps.txt)."""
    with (CSV_DIR / "iter3_transient_3h_temps.txt").open("r", encoding="latin-1") as f:
        rows = list(csv.reader(f))

    legend_row = rows[3]
    col_map: dict[str, int] = {}
    for idx in range(2, len(legend_row), 2):
        name = legend_row[idx].strip()
        if name:
            col_map[name] = idx

    data_rows = rows[6:]  # numeric rows start after header metadata
    wanted = [
        ("Winding (Hotspot)", "Winding Hotspot (SS: 50.36 °C)", C_RED, "-", 2.3),
        ("Winding (Avg)", "Winding Average (SS: 49.19 °C)", C_ORANGE, "--", 1.9),
        ("Stator Back Iron", "Stator Back Iron (SS: 44.84 °C)", C_PURPLE, "-", 1.7),
        ("Housing [Active]", "Housing Active (SS: 41.80 °C)", C_BLUE, "-", 1.7),
        ("Magnet", "Permanent Magnet (SS: 40.12 °C)", C_TEAL, "-", 1.9),
        ("Rotor Back Iron", "Rotor Back Iron (SS: 39.92 °C)", C_GOLD, "-.", 1.5),
        ("Ambient", "Ambient Temperature (25.0 °C)", C_GRAY, ":", 1.3),
    ]

    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    for key, label, col, ls, lw in wanted:
        cidx = col_map.get(key)
        if cidx is None:
            continue
        ts, ys = [], []
        for row in data_rows:
            if len(row) <= cidx + 1:
                continue
            try:
                t_val = float(row[cidx].replace(",", "."))
                y_val = float(row[cidx + 1].replace(",", "."))
                ts.append(t_val / 60.0)  # minutes
                ys.append(y_val)
            except ValueError:
                continue
        ax.plot(ts, ys, color=col, ls=ls, lw=lw, label=label)

    ax.set_xlabel("Time [minutes]")
    ax.set_ylabel("Temperature [°C]")
    ax.set_title("Transient Thermal Response at Rated Continuous Load (TENV Natural Convection, 25 °C Ambient)")
    ax.set_xlim(0, 180)
    ax.set_ylim(22, 56)
    ax.grid(True)
    ax.legend(loc="lower right", ncol=2, fontsize=8.0)

    # Safety margin callout box
    ax.text(
        6,
        52.3,
        "Thermal Limits & Margins:\n"
        "• Class F Winding Limit: 155 °C  →  104.6 °C margin\n"
        "• N30UH Magnet Limit: 180 °C   →  139.9 °C margin",
        fontsize=8.2,
        va="top",
        color=C_NAVY,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#F4F6F9", edgecolor=C_NAVY, alpha=0.95),
    )

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig08_transient_thermal.png")
    plt.close(fig)


def fig09_iteration_comparison() -> None:
    """4-panel Part E Design Iteration Comparison Dashboard (Iter 1 vs Iter 2 vs Iter 3)."""
    e = {i: parse_mcad_csv(CSV_DIR / f"iter{i}_emag.csv") for i in (1, 2, 3)}
    pout = [
        float(e[1]["Output Power_Operating point outside voltage limit."]),
        float(e[2]["Output Power"]),
        float(e[3]["Output Power"]),
    ]
    eff = [float(e[i]["System Efficiency"]) for i in (1, 2, 3)]
    idc = [float(e[i]["DC Supply Current (mean)"]) for i in (1, 2, 3)]
    ripple = [float(e[i]["Torque Ripple (MsVw) [%]"]) for i in (1, 2, 3)]
    cog = [float(e[i]["Cogging Torque Ripple (Vw)"]) * 1000.0 for i in (1, 2, 3)]  # mNm
    m_tot = [4.852, 3.455, 3.471]
    m_act = [2.344, 2.130, 2.141]

    iters = ["Iter 1\n(Initial)", "Iter 2\n(Volt & Mass)", "Iter 3\n(Final Skewed)"]
    x = np.arange(3)
    colors = [C_GRAY, C_ORANGE, C_TEAL]

    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.4))

    # Panel 1: Output Power vs 500 W +/- 5%
    ax = axes[0, 0]
    bars = ax.bar(x, pout, width=0.52, color=colors)
    ax.axhspan(475, 525, color=C_TEAL, alpha=0.14, label="±5% Spec Band (475–525 W)")
    ax.axhline(500, color=C_NAVY, lw=1.3, ls="--", label="Target = 500 W")
    for b, v in zip(bars, pout):
        ax.text(b.get_x() + b.get_width() / 2, v + 10, f"{v:.1f} W", ha="center", va="bottom", fontweight="bold", fontsize=8.8)
    ax.set_xticks(x); ax.set_xticklabels(iters)
    ax.set_ylabel("Output Power [W]")
    ax.set_title("(a) Rated Output Power vs ±5% Tolerance")
    ax.set_ylim(0, 710)
    ax.grid(True, axis="y"); ax.legend(loc="upper right", fontsize=7.8)

    # Panel 2: Torque Ripple (%) & Cogging Torque (mNm)
    ax = axes[0, 1]
    w = 0.35
    b1 = ax.bar(x - w / 2, ripple, width=w, color=C_NAVY, label="Torque Ripple [%]")
    ax.set_ylabel("Torque Ripple [%]", color=C_NAVY)
    ax.tick_params(axis="y", labelcolor=C_NAVY)
    ax.set_ylim(0, 10.0)
    for b, v in zip(b1, ripple):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.2, f"{v:.2f}%", ha="center", va="bottom", fontweight="bold", fontsize=8.2, color=C_NAVY)
    ax2 = ax.twinx()
    b2 = ax2.bar(x + w / 2, cog, width=w, color=C_GOLD, label="Cogging Torque [mNm]")
    ax2.set_ylabel("Cogging Torque [mNm]", color="#9A6700")
    ax2.tick_params(axis="y", labelcolor="#9A6700")
    ax2.set_ylim(0, 270)
    for b, v in zip(b2, cog):
        ax2.text(b.get_x() + b.get_width() / 2, v + 5, f"{v:.1f}" if v > 1 else f"{v:.2f}", ha="center", va="bottom", fontweight="bold", fontsize=8.0, color="#9A6700")
    ax.set_xticks(x); ax.set_xticklabels(iters)
    ax.set_title("(b) Torque Ripple & Cogging Torque Reduction")
    ax.grid(True, axis="y")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.8)

    # Panel 3: Total & Active Mass
    ax = axes[1, 0]
    b1 = ax.bar(x - w / 2, m_tot, width=w, color=C_BLUE, label="Total Motor Mass [kg]")
    b2 = ax.bar(x + w / 2, m_act, width=w, color=C_TEAL, label="Active Mass [kg]")
    for b, v in zip(b1, m_tot):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}", ha="center", va="bottom", fontweight="bold", fontsize=8.2)
    for b, v in zip(b2, m_act):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}", ha="center", va="bottom", fontsize=8.0, color=C_TEAL, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(iters)
    ax.set_ylabel("Mass [kg]")
    ax.set_title("(c) Motor Mass Optimization (-28.5% Total Mass)")
    ax.set_ylim(0, 5.7)
    ax.grid(True, axis="y"); ax.legend(loc="upper right", fontsize=7.8)

    # Panel 4: DC Input Current vs 2 A Limit & Efficiency vs 88% Limit
    ax = axes[1, 1]
    b1 = ax.bar(x - w / 2, idc, width=w, color=C_ORANGE, label="DC Current [A]")
    ax.axhline(2.0, color=C_RED, lw=1.4, ls="--", label="Max DC Limit (2.0 A)")
    ax.set_ylabel("DC Input Current [A]", color=C_ORANGE)
    ax.tick_params(axis="y", labelcolor=C_ORANGE)
    ax.set_ylim(0, 3.15)
    for b, v in zip(b1, idc):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.06, f"{v:.2f} A", ha="center", va="bottom", fontweight="bold", fontsize=8.0, color=C_ORANGE)
    ax2 = ax.twinx()
    b2 = ax2.bar(x + w / 2, eff, width=w, color=C_NAVY, label="Efficiency [%]")
    ax2.axhline(88.0, color=C_TEAL, lw=1.2, ls=":", label="Min Eff (88%)")
    ax2.set_ylabel("System Efficiency [%]", color=C_NAVY)
    ax2.tick_params(axis="y", labelcolor=C_NAVY)
    ax2.set_ylim(82, 99.5)
    for b, v in zip(b2, eff):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.1f}%", ha="center", va="bottom", fontweight="bold", fontsize=8.0, color=C_NAVY)
    ax.set_xticks(x); ax.set_xticklabels(iters)
    ax.set_title("(d) DC Current Limit & Efficiency Compliance")
    ax.grid(True, axis="y")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    leg = ax2.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=7.2, ncol=2, framealpha=0.96)
    leg.set_zorder(20)

    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig09_iteration_comparison.png")
    plt.close(fig)


def prepare_clean_screenshots() -> None:
    """Create side-by-side clean composite Motor-CAD figures (geometry & thermal) for crisp PDF layout."""
    # Composite A: Radial & Axial Cross-Sections side-by-side
    img_r = Image.open(SCR_DIR / "iter3_geom_radial.png")
    img_a = Image.open(SCR_DIR / "iter3_geom_axial.png")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.3))
    ax1.imshow(img_r); ax1.axis("off"); ax1.set_title("(a) Final Radial Cross-Section (12s/10p, Hollow Shaft)")
    ax2.imshow(img_a); ax2.axis("off"); ax2.set_title("(b) Final Axial Cross-Section (L_stk = 40.4 mm)")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig_mcad_geometry_pair.png")
    plt.close(fig)

    # Composite B: Thermal Housing Radial & Axial side-by-side
    img_tr = Image.open(SCR_DIR / "iter3_therm_geom_radial.png")
    img_ta = Image.open(SCR_DIR / "iter3_therm_geom_axial.png")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.3))
    ax1.imshow(img_tr); ax1.axis("off"); ax1.set_title("(a) Finned Housing Radial View (D_hsg = 122 mm)")
    ax2.imshow(img_ta); ax2.axis("off"); ax2.set_title("(b) Finned Housing & Flange Axial View")
    fig.tight_layout()
    fig.savefig(PLOT_DIR / "fig_mcad_thermal_geom.png")
    plt.close(fig)


def main() -> None:
    fig01_phasor_diagram()
    fig02_airgap_flux_density()
    fig03_backemf_and_currents()
    fig04_cogging_torque()
    fig05_load_torque()
    fig06_losses_and_flux()
    fig07_torque_speed_and_effmap()
    fig08_transient_thermal()
    fig09_iteration_comparison()
    prepare_clean_screenshots()
    print("Generated all 11 publication figures in", PLOT_DIR)


if __name__ == "__main__":
    main()
