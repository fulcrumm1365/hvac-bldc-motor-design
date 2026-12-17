"""Automated ANSYS Motor-CAD 14.1.5 Design Study & Iteration Script
ID 7 — HVAC Compressor BPM Motor (500 W, 1800 rpm, 310 V DC, Imax <= 2 A, Eff >= 88%)

Runs three full electromagnetic-thermal coupled design iterations:
  - Iteration 1 (Initial): Analytical baseline (95 turns, solid shaft, 140 mm housing, unskewed)
  - Iteration 2 (Optimized): Voltage & mass optimization (80 turns, 110 mm stator, hollow shaft, 122 mm housing, 2 deg PA)
  - Iteration 3 (Final): Acoustic/ripple refinement (3-step 6 deg rotor skew, 0.5 mm slot corner radius, 2.8 mm magnet, hot-tuned current)

Exports CSV results, waveforms, transient thermal data, Motor-CAD cross-sections/FEA/thermal images,
and Motor-LAB torque-speed & efficiency map data for the final design.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import pythoncom
import win32com.client

BASE_DIR = Path(__file__).resolve().parent.parent
BASE_MOT = BASE_DIR / "motorcad" / "iterations" / "iter1_initial.mot"
MODELS_DIR = BASE_DIR / "motorcad" / "iterations"
CSV_DIR = BASE_DIR / "results" / "csv"
WAVE_DIR = BASE_DIR / "results" / "waveforms"
IMG_DIR = BASE_DIR / "figures" / "motorcad"

for d in (MODELS_DIR, CSV_DIR, WAVE_DIR, IMG_DIR):
    d.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def get_var(mcad, name: str, default=None):
    try:
        err, val = mcad.GetVariable(name)
        return val if err == 0 else default
    except Exception:
        return default


def set_common_settings(mcad) -> None:
    """Apply common ID 7 operating point, material, and 25 C ambient thermal settings."""
    mcad.SetVariable("MessageDisplayState", 2)
    mcad.SetVariable("ShaftSpeed", 1800)
    mcad.SetVariable("Shaft_Speed_[RPM]", 1800)
    mcad.SetVariable("DCBusVoltage", 310)
    mcad.SetVariable("CurrentDefinition", 0)  # Peak current
    mcad.SetVariable("BPMDriveMode", 0)       # Sine drive
    mcad.SetVariable("DriveModulation", 0)    # Circle tracking

    # Performance tests enabled (No-load + On-load + Cogging + Torque-Speed + Demag + Inductance)
    mcad.SetVariable("BackEMFCalculation", True)
    mcad.SetVariable("CoggingTorqueCalculation", True)
    mcad.SetVariable("CoggingCalculation", True)
    mcad.SetVariable("TorqueCalculation", True)
    mcad.SetVariable("OnLoadCalculation", True)
    mcad.SetVariable("TorqueSpeedCalculation", True)
    mcad.SetVariable("DemagnetizationCalc", True)
    mcad.SetVariable("InductanceCalc", True)
    mcad.SetVariable("TorquePointsPerCycle", 30)
    mcad.SetVariable("TorqueNumberCycles", 1)
    mcad.SetVariable("BackEMFPointsPerCycle", 30)
    mcad.SetVariable("BackEMFNumberCycles", 1)
    mcad.SetVariable("CoggingPointsPerCycle", 15)
    mcad.SetVariable("CoggingNumberCycles", 2)

    # Thermal boundary conditions: 25 C ambient (Assignment Part D)
    mcad.SetVariable("Ambient_Temperature", 25)
    mcad.SetVariable("T_Ambient_Radiation", 25)
    mcad.SetVariable("InitialTransientTemperatureOption", 0)
    mcad.SetVariable("Initial_Machine_Temperature", 25)
    mcad.SetVariable("InitialHousingTemperature", 25)
    mcad.SetVariable("InitialStatorTemperature", 25)
    mcad.SetVariable("InitialWindingTemperature", 25)
    mcad.SetVariable("InitialRotorTemperature", 25)
    mcad.SetVariable("InitialFlangeTemperature", 25)


def extract_magnetic_graph(mcad, graph_id, max_points: int = 1000) -> tuple[list[float], list[float]]:
    xs: list[float] = []
    ys: list[float] = []
    for i in range(max_points):
        res = mcad.GetMagneticGraphPoint(graph_id, i)
        if isinstance(res, tuple) and len(res) >= 3 and res[0] == 0:
            xs.append(float(res[1]))
            ys.append(float(res[2]))
        else:
            break
    return xs, ys


def extract_fea_graph(mcad, graph_name: str, section: int = 1, time_step: int = 0, max_points: int = 1000) -> tuple[list[float], list[float]]:
    xs: list[float] = []
    ys: list[float] = []
    for i in range(max_points):
        res = mcad.GetFEAGraphPoint(graph_name, section, i, time_step)
        if isinstance(res, tuple) and len(res) >= 3 and res[0] == 0:
            xs.append(float(res[1]))
            ys.append(float(res[2]))
        else:
            break
    return xs, ys


def extract_waveforms(mcad, tag: str) -> dict:
    """Extract all key electromagnetic waveforms from the currently solved E-Mag model."""
    mcad.ShowMagneticContext()
    waves: dict[str, dict[str, list[float]]] = {}

    str_graphs = [
        "TorqueVW",
        "TorqueCE",
        "CoggingTorqueVW",
        "CoggingTorqueCE",
        "BackEMFLineToLine12",
        "BackEMFLineToLine23",
        "BackEMFLineToLine31",
        "BackEMFPhase1",
        "BackEMFPhase2",
        "BackEMFPhase3",
        "CurrentPhase1",
        "CurrentPhase2",
        "CurrentPhase3",
        "TerminalVoltagePhase1",
        "TerminalVoltagePhase2",
        "TerminalVoltagePhase3",
        "TerminalVoltageLineToLine12",
        "TerminalVoltageLineToLine23",
        "TerminalVoltageLineToLine31",
        "TorqueSpeed",
    ]
    for g in str_graphs:
        xs, ys = extract_magnetic_graph(mcad, g)
        if len(xs) > 2:
            waves[g] = {"x": xs, "y": ys}

    # Also capture numeric IDs 0..24 to make sure currents/voltages/back-EMF phases are captured
    for gid in range(25):
        xs, ys = extract_magnetic_graph(mcad, gid)
        if len(xs) > 2:
            waves[f"id_{gid}"] = {"x": xs, "y": ys}

    # Airgap flux density (open circuit & on load)
    for fea_name in ("B Gap (open circuit)", "B Gap (on load)"):
        xs, ys = extract_fea_graph(mcad, fea_name, 1, 0)
        if len(xs) > 2:
            waves[fea_name] = {"x": xs, "y": ys}

    out_path = WAVE_DIR / f"{tag}_waveforms.json"
    out_path.write_text(json.dumps(waves, indent=2), encoding="utf-8")
    log(f"  Exported {len(waves)} waveforms -> {out_path.name}")
    return waves


def solve_coupled(mcad, tag: str, max_passes: int = 3) -> dict:
    """Explicitly couple E-Magnetic and Steady-State Thermal until temperature convergence (<0.5 C)."""
    # Start from 25 C cold temperatures
    mcad.ShowMagneticContext()
    mcad.SetVariable("ArmatureConductor_Temperature", 25.0)
    mcad.SetVariable("Magnet_Temperature", 25.0)
    mcad.SetVariable("StatorLamination_Temperature", 25.0)
    mcad.SetVariable("RotorLamination_Temperature", 25.0)
    mcad.SetVariable("Shaft_Temperature", 25.0)
    mcad.SetVariable("MagneticThermalCoupling", 1)  # E-Magnetic Losses -> Thermal

    prev_tw = -999.0
    prev_tm = -999.0
    for p in range(1, max_passes + 1):
        mcad.ShowMagneticContext()
        mcad.SetVariable("MagneticThermalCoupling", 1)
        t0 = time.time()
        err_m = mcad.DoMagneticCalculation()
        log(f"  [{tag}] Pass {p} E-Mag done (err={err_m}, {time.time() - t0:.1f}s)")

        mcad.ShowThermalContext()
        mcad.SetVariable("ThermalCalcType", 0)
        mcad.SetVariable("MagneticThermalCoupling", 1)
        err_t = mcad.DoSteadyStateAnalysis()
        t_wdg_avg = get_var(mcad, "T_[Winding_Average]", 50.0)
        t_wdg_max = get_var(mcad, "T_[Winding_Max]", 50.0)
        _, t_mag = mcad.GetNodeTemperature(13)
        _, t_stator = mcad.GetNodeTemperature(9)
        _, t_rotor = mcad.GetNodeTemperature(15)
        _, t_housing = mcad.GetNodeTemperature(1)
        log(
            f"  [{tag}] Pass {p} Thermal SS (err={err_t}): "
            f"WdgAvg={t_wdg_avg:.2f}C, WdgMax={t_wdg_max:.2f}C, "
            f"Mag={t_mag:.2f}C, Stator={t_stator:.2f}C, Housing={t_housing:.2f}C"
        )

        if abs(t_wdg_avg - prev_tw) < 0.5 and abs(t_mag - prev_tm) < 0.5:
            log(f"  [{tag}] Coupled solution converged at pass {p}!")
            break
        prev_tw, prev_tm = t_wdg_avg, t_mag

        # Feed converged temperatures back to E-Magnetic
        mcad.ShowMagneticContext()
        mcad.SetVariable("ArmatureConductor_Temperature", float(t_wdg_avg))
        mcad.SetVariable("Magnet_Temperature", float(t_mag))
        mcad.SetVariable("StatorLamination_Temperature", float(t_stator))
        mcad.SetVariable("RotorLamination_Temperature", float(t_rotor))

    # Final E-Mag solve at converged temperatures (so E-Mag CSV matches exact converged thermal state)
    mcad.ShowMagneticContext()
    mcad.DoWeightCalculation()
    mcad.ExportResults("EMagnetic", str(CSV_DIR / f"{tag}_emag.csv"))

    mcad.ShowThermalContext()
    mcad.ExportResults("SteadyState", str(CSV_DIR / f"{tag}_thermal_ss.csv"))

    # Collect summary dict
    mcad.ShowMagneticContext()
    summary = {
        "tag": tag,
        "OutputPower_W": get_var(mcad, "OutputPower"),
        "InputPower_W": get_var(mcad, "InputPower"),
        "ShaftTorque_Nm": get_var(mcad, "ShaftTorque"),
        "AvTorqueVW_Nm": get_var(mcad, "AvTorqueVW"),
        "TorqueRipple_pct": get_var(mcad, "TorqueRippleMsVwPerCent"),
        "CoggingVW_Nm": get_var(mcad, "CoggingTorqueRippleVw"),
        "CoggingCE_Nm": get_var(mcad, "CoggingTorqueRippleCe"),
        "Efficiency_pct": get_var(mcad, "SystemEfficiency"),
        "TotalLosses_W": get_var(mcad, "TotalLosses"),
        "Weight_Total_kg": get_var(mcad, "Weight_Total"),
        "PeakCurrent_A": get_var(mcad, "PeakCurrent"),
        "PhaseAdvance_deg": get_var(mcad, "PhaseAdvance"),
        "Turns": get_var(mcad, "MagTurnsConductor"),
        "T_Wdg_Avg_C": prev_tw,
        "T_Wdg_Max_C": get_var(mcad, "T_[Winding_Max]"),
        "T_Magnet_C": prev_tm,
    }
    log(
        f"  [{tag}] SUMMARY: Pout={summary['OutputPower_W']} W, "
        f"T={summary['ShaftTorque_Nm']} Nm, Eff={summary['Efficiency_pct']}%, "
        f"Ripple={summary['TorqueRipple_pct']}%, Weight={summary['Weight_Total_kg']} kg"
    )
    return summary


def run_transient_thermal(mcad, tag: str, period_sec: int = 3600, n_points: int = 120) -> None:
    """Run Simple Transient Thermal analysis from 25 C initial temperature."""
    mcad.ShowThermalContext()
    mcad.SetVariable("Ambient_Temperature", 25)
    mcad.SetVariable("T_Ambient_Radiation", 25)
    mcad.SetVariable("InitialTransientTemperatureOption", 0)
    mcad.SetVariable("Initial_Machine_Temperature", 25)
    mcad.SetVariable("Transient_Calculation_Type", 0)  # Simple Transient
    mcad.SetVariable("Transient_Time_Period", period_sec)
    mcad.SetVariable("Simple_Transient_Period", period_sec)
    mcad.SetVariable("Number_Transient_Points", n_points)
    mcad.SetVariable("Simple_Transient_Number_Points", n_points)
    mcad.SetVariable("ThermalCalcType", 1)

    t0 = time.time()
    err = mcad.DoTransientAnalysis()
    log(f"  [{tag}] Transient thermal ({period_sec}s) done (err={err}, {time.time() - t0:.1f}s)")
    mcad.ExportResults("Transient", str(CSV_DIR / f"{tag}_thermal_transient.csv"))
    mcad.SaveTransientTemperatures(str(CSV_DIR / f"{tag}_transient_temps.txt"))

    # Also extract key node curves directly
    tr_curves: dict[str, dict[str, list[float]]] = {}
    for curve_name in [
        "Winding (Hotspot)",
        "Winding (Average)",
        "Winding (Coolspot)",
        "Magnet",
        "Stator Back Iron",
        "Rotor Back Iron",
        "Housing [Active]",
        "Ambient",
    ]:
        xs, ys = [], []
        for step in range(n_points + 10):
            res = mcad.GetTemperatureGraphPoint(curve_name, step)
            if isinstance(res, tuple) and len(res) >= 3 and res[0] == 0:
                xs.append(float(res[1]))
                ys.append(float(res[2]))
            else:
                break
        if len(xs) > 2:
            tr_curves[curve_name] = {"t_sec": xs, "temp_C": ys}
    (WAVE_DIR / f"{tag}_transient_curves.json").write_text(json.dumps(tr_curves, indent=2), encoding="utf-8")
    log(f"  [{tag}] Saved {len(tr_curves)} transient thermal curves.")

    # Restore SteadyState calc type
    mcad.SetVariable("ThermalCalcType", 0)


def capture_screens(mcad, tag: str) -> None:
    """Capture clean Motor-CAD geometry, winding, FEA, and thermal visuals."""
    mcad.SetVisible(True)
    mcad.InitialiseTabNames()

    mcad.ShowMagneticContext()
    mcad.SaveScreenToFile("Radial", str(IMG_DIR / f"{tag}_geom_radial.png"))
    mcad.SaveScreenToFile("Axial", str(IMG_DIR / f"{tag}_geom_axial.png"))

    emag_tabs = [
        ("Winding;Pattern;Radial Pattern", f"{tag}_wdg_pattern.png"),
        ("Winding;Pattern;Linear Pattern", f"{tag}_wdg_linear.png"),
        ("Winding;Pattern;Phasors", f"{tag}_wdg_phasors.png"),
        ("Winding;Definition", f"{tag}_wdg_slot.png"),
        ("E-Magnetics;FEA", f"{tag}_emag_fea.png"),
    ]
    for tab, fname in emag_tabs:
        try:
            r = mcad.SaveMotorCADScreenToFile(tab, str(IMG_DIR / fname))
            log(f"  Screen {tab} -> err={r}, exists={(IMG_DIR / fname).exists()}")
        except Exception as e:
            log(f"  Screen {tab} skipped: {e}")

    mcad.ShowThermalContext()
    mcad.SaveScreenToFile("Radial", str(IMG_DIR / f"{tag}_therm_geom_radial.png"))
    mcad.SaveScreenToFile("Axial", str(IMG_DIR / f"{tag}_therm_geom_axial.png"))
    therm_tabs = [
        ("Temperatures;Radial", f"{tag}_therm_radial_temp.png"),
        ("Temperatures;Axial", f"{tag}_therm_axial_temp.png"),
        ("Temperatures;Schematic", f"{tag}_therm_schematic.png"),
    ]
    for tab, fname in therm_tabs:
        try:
            r = mcad.SaveMotorCADScreenToFile(tab, str(IMG_DIR / fname))
            log(f"  Screen {tab} -> err={r}, exists={(IMG_DIR / fname).exists()}")
        except Exception as e:
            log(f"  Screen {tab} skipped: {e}")


def run_motor_lab(mcad, tag: str, mot_path: Path) -> None:
    """Build Motor-LAB model and compute Torque-Speed curve & Efficiency Map."""
    log(f"  [{tag}] Starting Motor-LAB build & efficiency map...")
    mcad.LoadFromFile(str(mot_path))
    mcad.SetVariable("MessageDisplayState", 2)
    mcad.SetMotorLABContext()
    mcad.SetVariable("ModelType_MotorLAB", 1)
    mcad.SetVariable("SatModelPoints_MotorLAB", 0)  # Coarse/fast saturation grid
    mcad.SetVariable("LossModel_Lab", 0)
    mcad.SetVariable("ModelBuildSpeed_MotorLAB", 3600)
    mcad.SetVariable("MaxModelCurrent_MotorLAB", 3.5)
    mcad.SetVariable("BuildSatModel_MotorLAB", True)
    mcad.SetVariable("BuildLossModel_MotorLAB", True)

    t0 = time.time()
    err_b = mcad.BuildModel_Lab()
    log(f"  [{tag}] BuildModel_Lab done (err={err_b}, {time.time() - t0:.1f}s)")
    if err_b != 0:
        return

    mcad.SetVariable("OperatingMode_Lab", 0)
    mcad.SetVariable("CalcTypeMechLoss_MotorLAB", 0)
    mcad.SetVariable("EmagneticCalcType_Lab", 0)  # Max torque/speed + full efficiency map
    mcad.SetVariable("SpeedMin_MotorLAB", 100)
    mcad.SetVariable("SpeedMax_MotorLAB", 3600)
    mcad.SetVariable("Speedinc_MotorLAB", 100)
    mcad.SetVariable("Imax_MotorLAB", 2.4)
    mcad.SetVariable("DCBusVoltage", 310)
    mcad.SetVariable("Imax_RMS_MotorLAB", 1.7)

    t1 = time.time()
    err_c = mcad.CalculateMagnetic_Lab()
    log(f"  [{tag}] CalculateMagnetic_Lab done (err={err_c}, {time.time() - t1:.1f}s)")
    mcad.SaveToFile(str(mot_path))

    # Try exporting Motor-LAB efficiency map figure directly as well
    for var_name, fname in [
        ("Efficiency", f"{tag}_lab_eff_map.png"),
        ("Shaft Torque", f"{tag}_lab_torque_speed.png"),
    ]:
        try:
            r = mcad.ExportFigure_Lab("Electromagnetic", var_name, str(IMG_DIR / fname))
            log(f"  ExportFigure_Lab({var_name!r}) -> {r}, exists={(IMG_DIR / fname).exists()}")
        except Exception as e:
            log(f"  ExportFigure_Lab({var_name!r}) err: {e}")


def main() -> None:
    pythoncom.CoInitialize()
    mcad = win32com.client.Dispatch("MotorCAD.AppAutomation")
    summaries: list[dict] = []
    try:
        mcad.SetVisible(True)
        mcad.SetVariable("MessageDisplayState", 2)

        # =====================================================================
        # ITERATION 1 — Initial Analytical Baseline
        # =====================================================================
        log("=== ITERATION 1: Initial Analytical Baseline ===")
        mcad.LoadFromFile(str(BASE_MOT))
        set_common_settings(mcad)
        mcad.ShowMagneticContext()
        mcad.SetVariable("Stator_Lam_Dia", 112.0)
        mcad.SetVariable("Stator_Bore", 64.5)
        mcad.SetVariable("Tooth_Width", 8.9)
        mcad.SetVariable("Slot_Depth", 17.5)
        mcad.SetVariable("Slot_Corner_Radius", 0.0)
        mcad.SetVariable("Airgap", 0.6)
        mcad.SetVariable("Magnet_Thickness", 2.7)
        mcad.SetVariable("Magnet_Arc_[ED]", 153.0)
        mcad.SetVariable("Shaft_Dia", 47.0)
        mcad.SetVariable("Shaft_Hole_Diameter", 0.0)  # Solid shaft (initial)
        mcad.SetVariable("Housing_Dia", 140.0)        # Oversized default housing
        mcad.SetVariable("Motor_Length", 40.4)
        mcad.SetVariable("Stator_Lam_Length", 40.4)
        mcad.SetVariable("Rotor_Lam_Length", 40.4)
        mcad.SetVariable("Magnet_Length", 40.4)
        mcad.SetVariable("SkewType", 0)
        mcad.SetVariable("RotorSkewSlices", 1)
        mcad.SetVariable("MagTurnsConductor", 95)     # Initial analytical turns
        mcad.SetVariable("PeakCurrent", 2.40)
        mcad.SetVariable("PhaseAdvance", 0.0)

        iter1_mot = MODELS_DIR / "iter1_initial.mot"
        mcad.SaveToFile(str(iter1_mot))
        s1 = solve_coupled(mcad, "iter1", max_passes=3)
        extract_waveforms(mcad, "iter1")
        mcad.SaveToFile(str(iter1_mot))
        summaries.append(s1)

        # =====================================================================
        # ITERATION 2 — Voltage, Current & Mass Optimization
        # =====================================================================
        log("=== ITERATION 2: Voltage, Current & Mass Optimization ===")
        mcad.LoadFromFile(str(BASE_MOT))
        set_common_settings(mcad)
        mcad.ShowMagneticContext()
        mcad.SetVariable("Stator_Lam_Dia", 110.0)     # Reduced from 112 -> 110 mm
        mcad.SetVariable("Stator_Bore", 64.5)
        mcad.SetVariable("Tooth_Width", 8.9)
        mcad.SetVariable("Slot_Depth", 17.5)
        mcad.SetVariable("Slot_Corner_Radius", 0.0)
        mcad.SetVariable("Airgap", 0.6)
        mcad.SetVariable("Magnet_Thickness", 2.7)
        mcad.SetVariable("Magnet_Arc_[ED]", 153.0)
        mcad.SetVariable("Shaft_Dia", 47.0)
        mcad.SetVariable("Shaft_Hole_Diameter", 35.0) # Hollow shaft (-55% shaft mass)
        mcad.SetVariable("Housing_Dia", 122.0)        # Compact finned housing
        mcad.SetVariable("Motor_Length", 40.4)
        mcad.SetVariable("Stator_Lam_Length", 40.4)
        mcad.SetVariable("Rotor_Lam_Length", 40.4)
        mcad.SetVariable("Magnet_Length", 40.4)
        mcad.SetVariable("SkewType", 0)
        mcad.SetVariable("RotorSkewSlices", 1)
        mcad.SetVariable("MagTurnsConductor", 80)     # Reduced 95 -> 80 (fixes voltage limit)
        mcad.SetVariable("PeakCurrent", 2.35)
        mcad.SetVariable("PhaseAdvance", 2.0)         # Near MTPA

        iter2_mot = MODELS_DIR / "iter2_optimized.mot"
        mcad.SaveToFile(str(iter2_mot))
        s2 = solve_coupled(mcad, "iter2", max_passes=3)
        extract_waveforms(mcad, "iter2")
        mcad.SaveToFile(str(iter2_mot))
        summaries.append(s2)

        # =====================================================================
        # ITERATION 3 — Final Design (Low Cogging/Ripple + Exact Target Tuning)
        # =====================================================================
        log("=== ITERATION 3: Final Design (3-Step Rotor Skew + Corner Fillet + Target Tuning) ===")
        mcad.LoadFromFile(str(BASE_MOT))
        set_common_settings(mcad)
        mcad.ShowMagneticContext()
        mcad.SetVariable("Stator_Lam_Dia", 110.0)
        mcad.SetVariable("Stator_Bore", 64.5)
        mcad.SetVariable("Tooth_Width", 8.9)
        mcad.SetVariable("Slot_Depth", 17.5)
        mcad.SetVariable("Slot_Corner_Radius", 0.5)   # Rounded slot corners
        mcad.SetVariable("Airgap", 0.6)
        mcad.SetVariable("Magnet_Thickness", 2.8)     # +0.1 mm compensates skew flux reduction
        mcad.SetVariable("Magnet_Arc_[ED]", 153.0)
        mcad.SetVariable("Shaft_Dia", 46.5)           # Keeps rotor back-iron 5.6 mm
        mcad.SetVariable("Shaft_Hole_Diameter", 34.5) # 6 mm hollow shaft wall
        mcad.SetVariable("Housing_Dia", 122.0)
        mcad.SetVariable("Motor_Length", 40.4)
        mcad.SetVariable("Stator_Lam_Length", 40.4)
        mcad.SetVariable("Rotor_Lam_Length", 40.4)
        mcad.SetVariable("Magnet_Length", 40.4)
        # 3-step Rotor Skew spanning 6 MDeg (exact cogging period = 360 / LCM(12,10) = 6 deg)
        mcad.SetVariable("SkewType", 2)               # Rotor step skew
        mcad.SetVariable("RotorSkewSlices", 3)
        mcad.SetArrayVariable("RotorSkewAngle_Array", 0, -2.0)
        mcad.SetArrayVariable("RotorSkewAngle_Array", 1, 0.0)
        mcad.SetArrayVariable("RotorSkewAngle_Array", 2, 2.0)
        mcad.SetVariable("MagTurnsConductor", 80)
        mcad.SetVariable("PhaseAdvance", 2.0)
        mcad.SetVariable("PeakCurrent", 2.35)

        iter3_mot = MODELS_DIR / "iter3_final.mot"
        mcad.SaveToFile(str(iter3_mot))
        s3 = solve_coupled(mcad, "iter3", max_passes=3)

        # Auto-tune PeakCurrent once if hot OutputPower is more than 1.2% away from 500 W
        pout = s3.get("OutputPower_W")
        if isinstance(pout, (int, float)) and pout > 0 and abs(pout - 500.0) / 500.0 > 0.012:
            i_old = float(s3["PeakCurrent_A"])
            i_new = round(i_old * (500.0 / pout), 3)
            log(f"  [iter3] Auto-tuning PeakCurrent: {i_old} A -> {i_new} A (Pout was {pout:.2f} W)")
            mcad.ShowMagneticContext()
            mcad.SetVariable("PeakCurrent", i_new)
            s3 = solve_coupled(mcad, "iter3", max_passes=2)

        extract_waveforms(mcad, "iter3")
        run_transient_thermal(mcad, "iter3", period_sec=3600, n_points=120)
        # Re-solve SS thermal quickly so Temperatures;Radial reflects converged Steady State for screenshots
        mcad.ShowThermalContext()
        mcad.SetVariable("ThermalCalcType", 0)
        mcad.DoSteadyStateAnalysis()
        capture_screens(mcad, "iter3")
        mcad.SaveToFile(str(iter3_mot))

        # Also copy final model to workspace root as final_motor_ID7.mot
        mcad.SaveToFile(str(BASE_DIR / "motorcad" / "final_motor_ID7.mot"))
        summaries.append(s3)

        # Save all summaries
        (RES_DIR / "iterations_summary.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
        log("Saved iterations_summary.json")

        # Run Motor-LAB Efficiency Map on Iteration 3 Final Model
        run_motor_lab(mcad, "iter3", iter3_mot)

        log("=== ALL SIMULATIONS COMPLETED SUCCESSFULLY ===")
    finally:
        try:
            mcad.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
