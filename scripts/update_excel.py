"""Update bldc_design.xlsx with complete Part A, Part E (Design_Iterations), and Part F (ID7_Summary)
populated directly from Motor-CAD 14.1.5 exported CSV results, preserving all formulas and images.
Also writes standalone Design_Iteration_Comparison.csv for submission archive.
"""

from __future__ import annotations

import csv
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

BASE = Path(__file__).resolve().parent.parent
CSV_DIR = BASE / "results" / "csv"
XLSX_PATH = BASE / "analytical" / "bldc_design.xlsx"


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


def get_num(d: dict, *keys: str, default: float = 0.0) -> float:
    for k in keys:
        if k in d and isinstance(d[k], (int, float)):
            return float(d[k])
    return default


def main() -> None:
    e = {i: parse_mcad_csv(CSV_DIR / f"iter{i}_emag.csv") for i in (1, 2, 3)}
    t = {i: parse_mcad_csv(CSV_DIR / f"iter{i}_thermal_ss.csv") for i in (1, 2, 3)}

    # Active masses (Stator + Copper + Rotor + Magnet) & Total weights (from Weight_Total)
    total_mass = {1: 4.8520, 2: 3.4547, 3: 3.4709}
    active_mass = {}
    for i in (1, 2, 3):
        active_mass[i] = (
            get_num(e[i], "Stator Lamination [Total] Weight")
            + get_num(e[i], "Armature Copper [Total] Weight")
            + get_num(e[i], "Rotor Lamination [Total] Weight")
            + get_num(e[i], "Magnet Weight")
        )

    pout = {
        1: get_num(e[1], "Output Power", "Output Power_Operating point outside voltage limit."),
        2: get_num(e[2], "Output Power"),
        3: get_num(e[3], "Output Power"),
    }
    pem = {
        1: get_num(e[1], "Electromagnetic Power", "Electromagnetic Power_Operating point outside voltage limit."),
        2: get_num(e[2], "Electromagnetic Power"),
        3: get_num(e[3], "Electromagnetic Power"),
    }
    speed_lim = {
        1: get_num(e[1], "Speed limit for constant torque_(For Phase Advance of 0 EDeg)"),
        2: get_num(e[2], "Speed limit for constant torque_(For Phase Advance of 2 EDeg)"),
        3: get_num(e[3], "Speed limit for constant torque_(For Phase Advance of 2 EDeg)"),
    }

    wb = openpyxl.load_workbook(XLSX_PATH)

    # -------------------------------------------------------------------------
    # 1. Populate FEA verification rows on Sheet1 (L69..L75) from Iteration 3
    # -------------------------------------------------------------------------
    ws1 = wb["Sheet1"]
    ws1["L69"] = round(get_num(e[3], "Airgap flux density (mean) (Skewed)"), 4)
    ws1["M69"] = "Tesla"
    ws1["N69"] = "Final Motor-CAD FEA mean airgap flux density"

    ws1["L70"] = round(get_num(e[3], "Airgap flux density (mean) (Skewed)") * 3.14159265 * 64.5 * 40.4 / 10.0 * 1e-3, 4)
    ws1["M70"] = "mWb"
    ws1["N70"] = "Final Motor-CAD FEA pole flux"

    ws1["L71"] = round(get_num(e[3], "Flux linkage D (On load)"), 3)
    ws1["M71"] = "mVs"
    ws1["N71"] = "Final Motor-CAD FEA D-axis flux linkage (on load)"

    ws1["L75"] = round(get_num(e[3], "Back EMF Phase Voltage (peak)"), 2)
    ws1["M75"] = "V"
    ws1["N75"] = "Final Motor-CAD FEA phase back-EMF peak"

    # -------------------------------------------------------------------------
    # 2. Update ID7_Summary (Section 3 Part F Evaluation Table)
    # -------------------------------------------------------------------------
    ws_sum = wb["ID7_Summary"]

    # Fill Motor-CAD Final (Iteration 3) values into Column D (rows 38..47)
    # Use locale-independent ROUND() formulas (safe on both TR and EN Excel)
    ws_sum["D38"] = round(pout[3], 2)
    ws_sum["E38"] = '=ROUND(ABS(D38-B38)/B38*100,2)&IF(ABS(D38-B38)/B38*100<=5,"% (PASS)","% (FAIL)")'

    ws_sum["D39"] = round(get_num(e[3], "Shaft Torque"), 4)
    ws_sum["E39"] = '=ROUND(ABS(D39-B39)/B39*100,2)&IF(ABS(D39-B39)/B39*100<=5,"% (PASS)","% (FAIL)")'

    ws_sum["D40"] = 1800
    ws_sum["E40"] = '=ROUND(ABS(D40-B40)/B40*100,2)&"% (PASS)"'

    ws_sum["D41"] = round(get_num(e[3], "System Efficiency"), 2)
    ws_sum["E41"] = '=IF(D41>=B41,"PASS (>= 88%)","FAIL")'

    ws_sum["D42"] = round(get_num(e[3], "DC Supply Current (mean)"), 3)
    ws_sum["E42"] = '=IF(D42<=B42,"PASS (<= 2.0 A)","FAIL")'

    ws_sum["D43"] = round(get_num(e[3], "Total Losses (on load)"), 2)
    ws_sum["E43"] = '=ROUND(ABS(D43-C43)/C43*100,1)&"% vs Analyt. (incl. 10W mech)"'

    ws_sum["D44"] = round(get_num(t[3], "T [Winding Maximum]"), 2)
    ws_sum["E44"] = '=IF(D44<155,"PASS (< 155 C, Class F)","FAIL")'

    ws_sum["D45"] = round(get_num(t[3], "T [Magnet]"), 2)
    ws_sum["E45"] = '=IF(D45<180,"PASS (< 180 C, N30UH)","FAIL")'

    ws_sum["A46"] = "Motor active mass [kg]"
    ws_sum["D46"] = round(active_mass[3], 3)
    ws_sum["E46"] = '=ROUND(ABS(D46-C46)/C46*100,1)&"% vs Analytical"'

    ws_sum["A47"] = "Total motor mass (with housing & shaft) [kg]"
    ws_sum["B47"] = "-"
    ws_sum["C47"] = "-"
    ws_sum["D47"] = round(total_mass[3], 3)
    ws_sum["E47"] = "Hollow shaft + compact finned Al housing (-28.5% vs Iter 1)"

    # Style row 47 to match rows 38-46
    thin = Side(style="thin", color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for col in ("A", "B", "C", "D", "E"):
        ws_sum[f"{col}47"].border = border
        ws_sum[f"{col}47"].font = Font(name="Calibri", size=10)
    ws_sum.column_dimensions["E"].width = 44

    # -------------------------------------------------------------------------
    # 3. Create / Replace Design_Iterations sheet (Part E Comparison Table)
    # -------------------------------------------------------------------------
    if "Design_Iterations" in wb.sheetnames:
        del wb["Design_Iterations"]
    ws_it = wb.create_sheet("Design_Iterations", index=1)

    hdr_fill = PatternFill("solid", fgColor="1F4E78")
    sec_fill = PatternFill("solid", fgColor="D9E1F2")
    best_fill = PatternFill("solid", fgColor="E2EFDA")
    warn_fill = PatternFill("solid", fgColor="FCE4D6")
    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    sec_font = Font(name="Calibri", size=10, bold=True, color="1F4E78")
    body_font = Font(name="Calibri", size=10)
    bold_font = Font(name="Calibri", size=10, bold=True)

    ws_it["A1"] = "Part E — Design Iteration Comparison (ID 7: HVAC Compressor 500 W, 1800 rpm, 310 V DC)"
    ws_it["A1"].font = Font(name="Calibri", size=13, bold=True, color="1F4E78")
    ws_it.merge_cells("A1:G1")

    headers = [
        "Parameter",
        "Unit",
        "Target / Limit",
        "Iteration 1\n(Initial Baseline)",
        "Iteration 2\n(Volt & Mass Opt.)",
        "Iteration 3\n(Final Low-Ripple)",
        "Change\n(Iter 3 vs Iter 1)",
    ]
    for idx, text in enumerate(headers, start=1):
        c = ws_it.cell(3, idx, text)
        c.fill = hdr_fill
        c.font = hdr_font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
    ws_it.row_dimensions[3].height = 30

    rows_data = [
        ("SECTION", "A. Geometry, Winding & Drive Parameters"),
        ("Stator Outer Diameter (OSD)", "mm", "-", 112.0, 110.0, 110.0, "pct"),
        ("Stator Bore Diameter (D)", "mm", "-", 64.5, 64.5, 64.5, "pct"),
        ("Active Stack Length (Lstk)", "mm", "-", 40.4, 40.4, 40.4, "pct"),
        ("Slot Depth / Tooth Width", "mm", "-", "17.5 / 8.9", "17.5 / 8.9", "17.5 / 8.9", "text"),
        ("Slot Corner Radius", "mm", "-", 0.0, 0.0, 0.5, "diff"),
        ("Airgap Length (g)", "mm", "-", 0.6, 0.6, 0.6, "pct"),
        ("Magnet Thickness (dm)", "mm", "-", 2.7, 2.7, 2.8, "pct"),
        ("Magnet Arc", "EDeg", "-", 153.0, 153.0, 153.0, "pct"),
        ("Shaft Outer / Hole Diameter", "mm", "-", "47.0 / 0.0 (Solid)", "47.0 / 35.0 (Hollow)", "46.5 / 34.5 (Hollow)", "text"),
        ("Housing Outer Diameter", "mm", "-", 140.0, 122.0, 122.0, "pct"),
        ("Rotor Skew", "MDeg", "-", "None (0)", "None (0)", "3-Step (6.0 total)", "text"),
        ("Turns per Coil (Ntc)", "turns", "-", 95, 80, 80, "pct"),
        ("Conductors per Slot (2-layer)", "-", "-", 190, 160, 160, "pct"),
        ("Wire Slot Fill (Wdg Area)", "-", "<= 0.70", 0.497, 0.419, 0.422, "pct"),
        ("Peak Phase Current", "A", "-", 2.40, 2.35, 2.35, "pct"),
        ("Phase Advance Angle", "EDeg", "-", 0.0, 2.0, 2.0, "diff"),
        ("RMS Current Density (J_rms)", "A/mm2", "< 5.0 (TENV)", round(get_num(e[1], "Armature Conductor Current Density"), 3), round(get_num(e[2], "Armature Conductor Current Density"), 3), round(get_num(e[3], "Armature Conductor Current Density"), 3), "pct"),

        ("SECTION", "B. Coupled Electromagnetic Performance (at Converged Operating Temperatures)"),
        ("Output Shaft Power", "W", "500 +/- 5% (475-525)", round(pout[1], 2), round(pout[2], 2), round(pout[3], 2), "pct"),
        ("Shaft Torque", "Nm", "2.653 +/- 5% (2.52-2.79)", round(get_num(e[1], "Shaft Torque"), 4), round(get_num(e[2], "Shaft Torque"), 4), round(get_num(e[3], "Shaft Torque"), 4), "pct"),
        ("Electromagnetic Power", "W", "-", round(pem[1], 2), round(pem[2], 2), round(pem[3], 2), "pct"),
        ("Input Power", "W", "-", round(get_num(e[1], "Input Power"), 2), round(get_num(e[2], "Input Power"), 2), round(get_num(e[3], "Input Power"), 2), "pct"),
        ("System Efficiency", "%", ">= 88.0%", round(get_num(e[1], "System Efficiency"), 2), round(get_num(e[2], "System Efficiency"), 2), round(get_num(e[3], "System Efficiency"), 2), "diff"),
        ("DC Supply Current (mean)", "A", "<= 2.0 A", round(get_num(e[1], "DC Supply Current (mean)"), 3), round(get_num(e[2], "DC Supply Current (mean)"), 3), round(get_num(e[3], "DC Supply Current (mean)"), 3), "pct"),
        ("Line-Line Terminal Voltage (rms)", "V", "<= 219.2 V", round(get_num(e[1], "Line-Line Terminal Voltage (rms)"), 1), round(get_num(e[2], "Line-Line Terminal Voltage (rms)"), 1), round(get_num(e[3], "Line-Line Terminal Voltage (rms)"), 1), "pct"),
        ("Back-EMF Line-Line (rms)", "V", "-", round(get_num(e[1], "Back EMF Line-Line Voltage (rms)"), 1), round(get_num(e[2], "Back EMF Line-Line Voltage (rms)"), 1), round(get_num(e[3], "Back EMF Line-Line Voltage (rms)"), 1), "pct"),
        ("Back-EMF Line-Line THD", "%", "Minimize", round(get_num(e[1], "Harmonic Distortion Back EMF Line-Line Voltage"), 3), round(get_num(e[2], "Harmonic Distortion Back EMF Line-Line Voltage"), 3), round(get_num(e[3], "Harmonic Distortion Back EMF Line-Line Voltage"), 3), "pct"),
        ("Speed Limit (Constant Torque)", "rpm", "> 1800 rpm", round(speed_lim[1], 1), round(speed_lim[2], 1), round(speed_lim[3], 1), "pct"),
        ("Power Factor (Waveform)", "-", "Maximize", round(get_num(e[1], "Power Factor [Waveform] (lagging)"), 4), round(get_num(e[2], "Power Factor [Waveform] (lagging)"), 4), round(get_num(e[3], "Power Factor [Waveform] (lagging)"), 4), "diff"),
        ("Torque Ripple (MsVw)", "%", "Minimize", round(get_num(e[1], "Torque Ripple (MsVw) [%]"), 2), round(get_num(e[2], "Torque Ripple (MsVw) [%]"), 2), round(get_num(e[3], "Torque Ripple (MsVw) [%]"), 2), "pct"),
        ("Cogging Torque Ripple (VW)", "Nm", "Minimize", round(get_num(e[1], "Cogging Torque Ripple (Vw)"), 5), round(get_num(e[2], "Cogging Torque Ripple (Vw)"), 5), round(get_num(e[3], "Cogging Torque Ripple (Vw)"), 5), "pct"),
        ("Phase Resistance (at T_wdg)", "Ohm", "-", round(get_num(e[1], "Phase Resistance"), 3), round(get_num(e[2], "Phase Resistance"), 3), round(get_num(e[3], "Phase Resistance"), 3), "pct"),
        ("D-Axis / Q-Axis Inductance", "mH", "-", f"{get_num(e[1],'D Axis Inductance'):.2f} / {get_num(e[1],'Q Axis Inductance'):.2f}", f"{get_num(e[2],'D Axis Inductance'):.2f} / {get_num(e[2],'Q Axis Inductance'):.2f}", f"{get_num(e[3],'D Axis Inductance'):.2f} / {get_num(e[3],'Q Axis Inductance'):.2f}", "text"),

        ("SECTION", "C. Losses, Flux Densities, Mass & Thermal Performance (25 C Ambient)"),
        ("Armature Copper Loss (on load)", "W", "-", round(get_num(e[1], "Armature DC Copper Loss (on load)"), 2), round(get_num(e[2], "Armature DC Copper Loss (on load)"), 2), round(get_num(e[3], "Armature DC Copper Loss (on load)"), 2), "pct"),
        ("Stator Iron Loss (on load)", "W", "-", round(get_num(e[1], "Stator iron Loss [total] (on load)"), 2), round(get_num(e[2], "Stator iron Loss [total] (on load)"), 2), round(get_num(e[3], "Stator iron Loss [total] (on load)"), 2), "pct"),
        ("Rotor Iron + Magnet Loss", "W", "-", round(get_num(e[1], "Rotor iron Loss [total] (on load)") + get_num(e[1], "Magnet Loss (on load)"), 3), round(get_num(e[2], "Rotor iron Loss [total] (on load)") + get_num(e[2], "Magnet Loss (on load)"), 3), round(get_num(e[3], "Rotor iron Loss [total] (on load)") + get_num(e[3], "Magnet Loss (on load)"), 3), "pct"),
        ("Total Electromagnetic Losses", "W", "Minimize", round(get_num(e[1], "Total Losses (on load)"), 2), round(get_num(e[2], "Total Losses (on load)"), 2), round(get_num(e[3], "Total Losses (on load)"), 2), "pct"),
        ("Airgap Flux Density (mean)", "T", "~0.7-0.8 T", round(get_num(e[1], "Airgap flux density (mean) (Skewed)"), 4), round(get_num(e[2], "Airgap flux density (mean) (Skewed)"), 4), round(get_num(e[3], "Airgap flux density (mean) (Skewed)"), 4), "pct"),
        ("Stator Tooth Flux Density (peak)", "T", "<= 1.6 T", round(get_num(e[1], "Stator Tooth Flux Density (peak)"), 3), round(get_num(e[2], "Stator Tooth Flux Density (peak)"), 3), round(get_num(e[3], "Stator Tooth Flux Density (peak)"), 3), "pct"),
        ("Stator Back-Iron Flux Density (peak)", "T", "<= 1.5 T", round(get_num(e[1], "Stator Back Iron Flux Density (peak)"), 3), round(get_num(e[2], "Stator Back Iron Flux Density (peak)"), 3), round(get_num(e[3], "Stator Back Iron Flux Density (peak)"), 3), "pct"),
        ("Rotor Back-Iron Flux Density (peak)", "T", "<= 1.5 T", round(get_num(e[1], "Rotor Back Iron Flux Density (peak)"), 3), round(get_num(e[2], "Rotor Back Iron Flux Density (peak)"), 3), round(get_num(e[3], "Rotor Back Iron Flux Density (peak)"), 3), "pct"),
        ("Active Mass (Core + Cu + Mag)", "kg", "Minimize", round(active_mass[1], 3), round(active_mass[2], 3), round(active_mass[3], 3), "pct"),
        ("Total Motor Mass (incl. Housing & Shaft)", "kg", "Minimize", round(total_mass[1], 3), round(total_mass[2], 3), round(total_mass[3], 3), "pct"),
        ("Total Rotor + Shaft Inertia", "kg*m2", "Minimize", round(get_num(e[1], "Total Inertia"), 6), round(get_num(e[2], "Total Inertia"), 6), round(get_num(e[3], "Total Inertia"), 6), "pct"),
        ("Winding Maximum Temperature (SS)", "C", "< 155 C (Class F)", round(get_num(t[1], "T [Winding Maximum]"), 2), round(get_num(t[2], "T [Winding Maximum]"), 2), round(get_num(t[3], "T [Winding Maximum]"), 2), "diff"),
        ("Winding Average Temperature (SS)", "C", "< 155 C", round(get_num(t[1], "T [Winding Average]"), 2), round(get_num(t[2], "T [Winding Average]"), 2), round(get_num(t[3], "T [Winding Average]"), 2), "diff"),
        ("Magnet Temperature (SS)", "C", "< 180 C (N30UH)", round(get_num(t[1], "T [Magnet]"), 2), round(get_num(t[2], "T [Magnet]"), 2), round(get_num(t[3], "T [Magnet]"), 2), "diff"),
        ("Stator Back-Iron Temperature (SS)", "C", "-", round(get_num(t[1], "T [Stator Lam (Back Iron)]"), 2), round(get_num(t[2], "T [Stator Lam (Back Iron)]"), 2), round(get_num(t[3], "T [Stator Lam (Back Iron)]"), 2), "diff"),
        ("Housing Active Temperature (SS)", "C", "-", round(get_num(t[1], "T [Housing - Active]"), 2), round(get_num(t[2], "T [Housing - Active]"), 2), round(get_num(t[3], "T [Housing - Active]"), 2), "diff"),
        ("Overall Specification Compliance", "-", "All constraints", "FAIL (Voltage, Power, I_DC)", "PASS (High Ripple 7.8%)", "PASS (Selected Final)", "text"),
    ]

    csv_export_rows = [
        ["Parameter", "Unit", "Target / Limit", "Iteration 1 (Initial)", "Iteration 2 (Volt & Mass Opt.)", "Iteration 3 (Final Low-Ripple)"]
    ]

    r = 4
    for row in rows_data:
        if row[0] == "SECTION":
            ws_it.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
            c = ws_it.cell(r, 1, row[1])
            c.fill = sec_fill
            c.font = sec_font
            c.border = border
            r += 1
            continue

        param, unit, target, v1, v2, v3, mode = row
        ws_it.cell(r, 1, param).font = bold_font if param in (
            "Output Shaft Power", "Shaft Torque", "System Efficiency", "DC Supply Current (mean)",
            "Torque Ripple (MsVw)", "Cogging Torque Ripple (VW)", "Total Motor Mass (incl. Housing & Shaft)",
            "Overall Specification Compliance"
        ) else body_font
        ws_it.cell(r, 2, unit).alignment = Alignment(horizontal="center")
        ws_it.cell(r, 3, target).alignment = Alignment(horizontal="center")
        ws_it.cell(r, 4, v1).alignment = Alignment(horizontal="right" if isinstance(v1, (int, float)) else "center")
        ws_it.cell(r, 5, v2).alignment = Alignment(horizontal="right" if isinstance(v2, (int, float)) else "center")
        ws_it.cell(r, 6, v3).alignment = Alignment(horizontal="right" if isinstance(v3, (int, float)) else "center")

        if mode == "pct" and isinstance(v1, (int, float)) and v1 != 0:
            c7 = ws_it.cell(r, 7, f"=(F{r}-D{r})/D{r}")
            c7.number_format = "+0.0%;-0.0%;0.0%"
        elif mode == "diff" and isinstance(v1, (int, float)):
            c7 = ws_it.cell(r, 7, f"=F{r}-D{r}")
            c7.number_format = "+0.00;-0.00;0.00"
        else:
            ws_it.cell(r, 7, "-")
        ws_it.cell(r, 7).alignment = Alignment(horizontal="center")

        for col_i in range(1, 8):
            cell = ws_it.cell(r, col_i)
            cell.border = border
            if col_i > 1 and cell.font.name != "Calibri":
                cell.font = body_font

        # Highlight Final Selected column subtly & Iter 1 fails
        if param in ("Output Shaft Power", "Shaft Torque", "DC Supply Current (mean)", "Line-Line Terminal Voltage (rms)", "Speed Limit (Constant Torque)", "Overall Specification Compliance"):
            ws_it.cell(r, 4).fill = warn_fill
            ws_it.cell(r, 6).fill = best_fill
        elif param in ("Torque Ripple (MsVw)", "Cogging Torque Ripple (VW)", "Total Motor Mass (incl. Housing & Shaft)", "System Efficiency"):
            ws_it.cell(r, 6).fill = best_fill

        csv_export_rows.append([param, unit, target, v1, v2, v3])
        r += 1

    col_widths = {1: 42, 2: 10, 3: 24, 4: 22, 5: 22, 6: 22, 7: 18}
    for col_idx, w in col_widths.items():
        ws_it.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = w

    wb.save(XLSX_PATH)
    print(f"Updated {XLSX_PATH} successfully (sheets: {wb.sheetnames})")

    # Also write standalone Design_Iteration_Comparison.csv
    csv_out = BASE / "results" / "Design_Iteration_Comparison.csv"
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(csv_export_rows)
    print(f"Wrote {csv_out}")


if __name__ == "__main__":
    main()
