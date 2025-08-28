import math
import streamlit as st

###############################################################################
# Constants & Utility Functions
###############################################################################
G_SI = 9.80665  # m/s^2
HP_TO_KW = 0.745699872
KW_TO_HP = 1.0 / HP_TO_KW
W_TO_KW = 1.0 / 1000.0

def clamp_eff(eta_pct: float) -> float:
    eta = (eta_pct or 0) / 100.0
    return max(1e-4, min(eta, 0.9999))

def sg_to_density_si(sg: float) -> float:
    return (sg or 1.0) * 1000.0

def us_gpm_to_m3s(q_gpm: float) -> float:
    return (q_gpm or 0.0) * 0.003785411784 / 60.0

def m3s_to_us_gpm(q_m3s: float) -> float:
    return q_m3s * 60.0 / 0.003785411784

def ft_to_m(x_ft: float) -> float:
    return (x_ft or 0.0) * 0.3048

def m_to_ft(x_m: float) -> float:
    return (x_m or 0.0) / 0.3048

def psi_to_pa(p_psi: float) -> float:
    return (p_psi or 0.0) * 6894.757293168

def kpa_to_pa(p_kpa: float) -> float:
    return (p_kpa or 0.0) * 1000.0

def pa_to_head_m(delta_p_pa: float, rho: float) -> float:
    if rho <= 0:
        return 0.0
    return delta_p_pa / (rho * G_SI)

def pipe_velocity(flow_m3s: float, diameter_m: float) -> float:
    if (flow_m3s or 0) <= 0 or (diameter_m or 0) <= 0:
        return 0.0
    area = math.pi * (diameter_m**2) / 4.0
    return flow_m3s / area

###############################################################################
# Power Calculations
###############################################################################
def power_basic_si(q_lps, head_m, sg, eta_pct):
    q_m3s = (q_lps or 0.0) / 1000.0
    H = head_m or 0.0
    rho = sg_to_density_si(sg or 1.0)
    eta = clamp_eff(eta_pct)
    hydraulic_W = rho * G_SI * q_m3s * H
    hydraulic_kW = hydraulic_W * W_TO_KW
    brake_kW = hydraulic_kW / eta
    brake_HP = brake_kW * KW_TO_HP
    return hydraulic_kW, brake_kW, brake_HP

def power_basic_us(q_gpm, head_ft, sg, eta_pct):
    Q = q_gpm or 0.0
    H = head_ft or 0.0
    SG = sg or 1.0
    eta = clamp_eff(eta_pct)
    hydraulic_HP = (Q * H * SG) / 3960.0
    brake_HP = hydraulic_HP / eta
    brake_kW = brake_HP * HP_TO_KW
    return hydraulic_HP * HP_TO_KW, brake_kW, brake_HP

def derive_head_si(q_lps, p1_kpa, p2_kpa, z1_m, z2_m, d1_mm, d2_mm, h_loss_m, sg):
    q_m3s = (q_lps or 0.0) / 1000.0
    rho = sg_to_density_si(sg or 1.0)
    delta_p_pa = kpa_to_pa((p2_kpa or 0.0) - (p1_kpa or 0.0))
    term_pressure = pa_to_head_m(delta_p_pa, rho)

    d1_m = (d1_mm or 0.0) / 1000.0
    d2_m = (d2_mm or 0.0) / 1000.0
    v1 = pipe_velocity(q_m3s, d1_m) if d1_m > 0 else 0.0
    v2 = pipe_velocity(q_m3s, d2_m) if d2_m > 0 else 0.0
    term_velocity = (v2**2 - v1**2) / (2.0 * G_SI)

    term_elevation = (z2_m or 0.0) - (z1_m or 0.0)
    term_losses = h_loss_m or 0.0
    H = term_pressure + term_velocity + term_elevation + term_losses
    return max(0.0, H), term_pressure, term_velocity, term_elevation, term_losses

def derive_head_us(q_gpm, p1_psi, p2_psi, z1_ft, z2_ft, d1_in, d2_in, h_loss_ft, sg):
    q_m3s = us_gpm_to_m3s(q_gpm or 0.0)
    rho = sg_to_density_si(sg or 1.0)
    delta_p_pa = psi_to_pa((p2_psi or 0.0) - (p1_psi or 0.0))
    term_pressure_m = pa_to_head_m(delta_p_pa, rho)

    d1_m = ((d1_in or 0.0) * 0.0254)
    d2_m = ((d2_in or 0.0) * 0.0254)
    v1 = pipe_velocity(q_m3s, d1_m) if d1_m > 0 else 0.0
    v2 = pipe_velocity(q_m3s, d2_m) if d2_m > 0 else 0.0
    term_velocity_m = (v2**2 - v1**2) / (2.0 * G_SI)

    term_elevation_m = ft_to_m((z2_ft or 0.0) - (z1_ft or 0.0))
    term_losses_m = ft_to_m(h_loss_ft or 0.0)

    H_m = term_pressure_m + term_velocity_m + term_elevation_m + term_losses_m
    return m_to_ft(max(0.0, H_m)), m_to_ft(term_pressure_m), m_to_ft(term_velocity_m), m_to_ft(term_elevation_m), m_to_ft(term_losses_m)

###############################################################################
# Streamlit UI
###############################################################################
st.set_page_config(page_title="Pump Power Calculator", layout="wide")

st.title("🧮 Pump Power Calculator (Civil/Mechanical – Fluids)")
mode = st.radio("Choose Calculation Mode", ["Basic", "Advanced"])

unit_system = st.radio("Unit System", ["SI", "US"])

if mode == "Basic":
    st.subheader("Basic Input Parameters")
    if unit_system == "SI":
        q = st.number_input("Flow rate Q (L/s)", value=20.0)
        H = st.number_input("Total Dynamic Head H (m)", value=30.0)
    else:
        q = st.number_input("Flow rate Q (gpm)", value=317.0)
        H = st.number_input("Total Dynamic Head H (ft)", value=98.4)

    sg = st.number_input("Specific Gravity (SG)", value=1.0)
    eta = st.slider("Pump Efficiency (%)", 1, 95, value=75)

    if st.button("Calculate Power"):
        if unit_system == "SI":
            hyd_kW, brake_kW, brake_hp = power_basic_si(q, H, sg, eta)
        else:
            hyd_kW, brake_kW, brake_hp = power_basic_us(q, H, sg, eta)

        st.success(f"Hydraulic Power: {hyd_kW:.3f} kW")
        st.success(f"Required Brake Power: {brake_kW:.3f} kW | {brake_hp:.3f} HP")

else:
    st.subheader("Advanced Head Derivation + Power")
    sg = st.number_input("Specific Gravity (SG)", value=1.0)
    eta = st.slider("Pump Efficiency (%)", 1, 95, value=75)

    if unit_system == "SI":
        q = st.number_input("Flow rate Q (L/s)", value=20.0)
        p1 = st.number_input("Suction Pressure P1 (kPa)", value=0.0)
        p2 = st.number_input("Discharge Pressure P2 (kPa)", value=300.0)
        z1 = st.number_input("Suction Elevation z1 (m)", value=0.0)
        z2 = st.number_input("Discharge Elevation z2 (m)", value=0.0)
        d1 = st.number_input("Suction Diameter D1 (mm)", value=100.0)
        d2 = st.number_input("Discharge Diameter D2 (mm)", value=100.0)
        hl = st.number_input("Head Loss h_f (m)", value=5.0)

        if st.button("Derive Head & Calculate"):
            H, tP, tV, tZ, tL = derive_head_si(q, p1, p2, z1, z2, d1, d2, hl, sg)
            hyd_kW, brake_kW, brake_hp = power_basic_si(q, H, sg, eta)
            st.info(f"Total Dynamic Head: {H:.3f} m")
            st.caption(f"Breakdown → Pressure: {tP:.3f} m, Velocity: {tV:.3f} m, Elevation: {tZ:.3f} m, Losses: {tL:.3f} m")
            st.success(f"Hydraulic Power: {hyd_kW:.3f} kW")
            st.success(f"Required Brake Power: {brake_kW:.3f} kW | {brake_hp:.3f} HP")

    else:
        q = st.number_input("Flow rate Q (gpm)", value=317.0)
        p1 = st.number_input("Suction Pressure P1 (psi)", value=0.0)
        p2 = st.number_input("Discharge Pressure P2 (psi)", value=43.5)
        z1 = st.number_input("Suction Elevation z1 (ft)", value=0.0)
        z2 = st.number_input("Discharge Elevation z2 (ft)", value=0.0)
        d1 = st.number_input("Suction Diameter D1 (in)", value=4.0)
        d2 = st.number_input("Discharge Diameter D2 (in)", value=4.0)
        hl = st.number_input("Head Loss h_f (ft)", value=16.4)

        if st.button("Derive Head & Calculate"):
            H, tP, tV, tZ, tL = derive_head_us(q, p1, p2, z1, z2, d1, d2, hl, sg)
            hyd_kW, brake_kW, brake_hp = power_basic_us(q, H, sg, eta)
            st.info(f"Total Dynamic Head: {H:.3f} ft")
            st.caption(f"Breakdown → Pressure: {tP:.3f} ft, Velocity: {tV:.3f} ft, Elevation: {tZ:.3f} ft, Losses: {tL:.3f} ft")
            st.success(f"Hydraulic Power: {hyd_kW:.3f} kW")
            st.success(f"Required Brake Power: {brake_kW:.3f} kW | {brake_hp:.3f} HP")
