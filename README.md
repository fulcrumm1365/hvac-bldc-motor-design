# 500 W, 1800 rpm, 310 V DC Brushless Permanent Magnet Motor Design (HVAC Compressor)

Analytical sizing, 2D multi-slice finite-element electromagnetic analysis, coupled steady-state and 3-hour transient thermal modeling, Motor-LAB wide-speed mapping, and three-stage iterative optimization of a **12-slot / 10-pole surface-mounted radial BPM motor** for continuous-duty (S1) HVAC compressor operation.

<p align="center">
  <img src="figures/plots/fig_mcad_geometry_pair.png" alt="Final 12-Slot / 10-Pole BPM Motor Geometry" width="760">
</p>

## Key Specifications & Final Compliance

| Parameter | Target / Constraint | Analytical (Excel) | Motor-CAD Final (Iter 3) | Status |
| :--- | :---: | :---: | :---: | :---: |
| Application | HVAC Compressor (S1) | Surface-Mounted BPM | 12s / 10p, 3-Step 6° Skew | — |
| Rated Mechanical Output Power | `500 W` (±5%: 475–525 W) | 500.0 W | **503.10 W** | PASS (+0.62%) |
| Rated Shaft Torque | `2.653 Nm` (±5%) | 2.653 Nm | **2.669 Nm** | PASS (+0.60%) |
| Rated Speed | `1800 rpm` (fixed) | 1800 rpm | **1800 rpm** | PASS |
| DC Bus Voltage | `310 V DC` (fixed) | 310 V | **310 V** ($V_{\text{LL}} = 193.3\text{ V}_{\text{rms}}$) | PASS (+11.8% margin) |
| System Efficiency | `≥ 88.0%` | 90.36% | **92.03%** | PASS (+4.03 pp) |
| Mean DC Input Current | `≤ 2.00 A` | 1.833 A | **1.763 A** | PASS (-11.9%) |
| Torque Ripple (MsVw) | Minimize | — | **1.01%** (0.028 Nm pk-pk) | -84.6% vs. Iter 1 |
| Cogging Torque (VW) | Minimize | — | **0.45 mNm** pk-pk | -99.8% vs. Iter 1 |
| Back-EMF Line-Line THD | Minimize | — | **0.253%** | -69.3% vs. Iter 1 |
| Active / Total Motor Mass | Minimize | 2.070 kg (active) | **2.141 / 3.471 kg** | -28.5% total mass |
| Winding Max Temp (25 °C amb.) | `< 155 °C` (Class F) | 80.0 °C (assumed) | **50.36 °C** (Avg: 49.19 °C) | PASS (104.6 °C margin) |
| Magnet Temp (N30UH) | `< 180 °C` | 80.0 °C (assumed) | **40.12 °C** | PASS (139.9 °C margin) |

---

## Design Iterations Summary

Three coupled E-Magnetic $\leftrightarrow$ Thermal iterations were executed in **Ansys Motor-CAD v14.1.5** via Python ActiveX/COM automation until thermal convergence ($\Delta T < 0.05\ ^\circ\text{C}$):

1. **Iteration 1 (`iter1_initial.mot`) — Analytical Baseline:** 95 turns/coil, 112 mm stator OD, solid 47 mm shaft, 140 mm housing, 2.40 A peak, 0° phase advance, unskewed. Exceeded the 310 V DC voltage limit ($V_{\text{LL}} = 234.9\text{ V}_{\text{rms}} > 219.2\text{ V}_{\text{rms}}$), output power (617.3 W), and DC current ceiling (2.148 A), with 4.852 kg total mass.
2. **Iteration 2 (`iter2_optimized.mot`) — Voltage & Mass Optimization:** Reduced turns to 80/coil, trimmed stator OD to 110 mm, introduced a hollow shaft (47/35 mm) and compact 122 mm axially finned TENV housing, trimmed peak current to 2.35 A, and added 2° MTPA phase advance. All electrical and thermal specs passed (505.3 W, 92.04%, 1.771 A, 3.455 kg — 28.8% lighter), but unskewed torque ripple (7.78%) and cogging torque (209.2 mNm) remained high for quiet HVAC operation.
3. **Iteration 3 (`iter3_final.mot` / `final_motor_ID7.mot`) — Acoustic & Ripple Refinement:** Added 3-step 6° mechanical rotor skew ($[-2^\circ, 0^\circ, +2^\circ]$, matching one exact cogging period $360^\circ/\mathrm{LCM}(12,10)=6^\circ$), 0.5 mm slot corner fillets, and 2.8 mm magnet thickness on a 46.5/34.5 mm hollow shaft. Reduced torque ripple to **1.01%** (-87% vs. Iter 2) and cogging torque to **0.45 mNm** (-99.8%) while centering output power at **503.10 W** and efficiency at **92.03%**.

---

## Visual Results

### 2D FEA Magnetic Flux Density & Load Torque Ripple Cancellation
| Rated-Load 2D FEA Flux Distribution | Load Torque & 3-Step Skew Cancellation |
| :---: | :---: |
| ![2D FEA Flux Density](figures/motorcad/iter3_emag_fea_onload.png) | ![Load Torque Comparison](figures/plots/fig05_load_torque_comparison.png) |

### Wide-Speed Efficiency Map & 3-Hour Transient Thermal Response
| Torque-Speed Envelope & Efficiency Map | 3-Hour Transient Heating (25 °C Ambient) |
| :---: | :---: |
| ![Torque-Speed and Efficiency Map](figures/plots/fig07_torque_speed_and_effmap.png) | ![3-Hour Transient Thermal](figures/plots/fig08_transient_thermal.png) |

### Multi-Iteration Design Progression
<p align="center">
  <img src="figures/plots/fig09_iteration_comparison.png" alt="Design Iteration Comparison" width="840">
</p>

---

## Repository Structure

```text
hvac-bldc-motor-design/
├── README.md
├── requirements.txt
├── .gitignore
├── analytical/
│   └── bldc_design.xlsx                  # Live-formula analytical sizing & Part E/F workbook
├── motorcad/
│   ├── final_motor_ID7.mot               # Final converged Iteration 3 Motor-CAD model
│   └── iterations/
│       ├── iter1_initial.mot             # Iteration 1 baseline model
│       ├── iter2_optimized.mot           # Iteration 2 voltage & mass optimized model
│       └── iter3_final.mot               # Iteration 3 final skewed model
├── results/
│   ├── Design_Iteration_Comparison.csv   # Quantitative Iteration 1–3 comparison table
│   ├── csv/                              # Exported Motor-CAD EMag, SS thermal & 3h transient CSVs
│   └── waveforms/                        # Extracted JSON waveforms & Motor-LAB .mat maps
├── figures/
│   ├── plots/                            # 11 publication-quality 300 DPI Matplotlib figures
│   └── motorcad/                         # 13 Motor-CAD geometry, winding, FEA & thermal captures
├── report/
│   ├── Motor_Design_Report_ID7.pdf       # Final technical report (cover + 19 pages)
│   ├── Motor_Design_Report_ID7.tex       # Reproducible LaTeX source
│   └── ytu_logo.png                      # Cover page university seal
└── scripts/
    ├── run_design_study.py               # Coupled EMag-Thermal automation (Motor-CAD v14.1.5 COM)
    ├── generate_plots.py                 # Generates all 300 DPI plots from results/
    └── update_excel.py                   # Populates analytical/bldc_design.xlsx & comparison CSV
```

---

## Reproducing the Workflow

### 1. Python Environment
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Regenerate Plots & Excel Summary (No Motor-CAD Required)
All simulation CSVs, JSON waveforms, and `.mat` maps are included in `results/`:
```bash
python scripts/generate_plots.py
python scripts/update_excel.py
```

### 3. Re-Run Coupled Motor-CAD Simulations (Windows + Ansys Motor-CAD v14.1.5)
Requires Ansys Motor-CAD v14.1.5 registered for ActiveX/COM (`MotorCAD.AppAutomation`):
```bash
python scripts/run_design_study.py
```

### 4. Recompile the LaTeX Report
```bash
cd report
pdflatex Motor_Design_Report_ID7.tex
pdflatex Motor_Design_Report_ID7.tex
```

---

## Report & Workbook Links
- Full Technical Report (PDF): [report/Motor_Design_Report_ID7.pdf](report/Motor_Design_Report_ID7.pdf)
- Analytical Design & Evaluation Workbook: [analytical/bldc_design.xlsx](analytical/bldc_design.xlsx)
- Final Motor-CAD Model: [motorcad/final_motor_ID7.mot](motorcad/final_motor_ID7.mot)
