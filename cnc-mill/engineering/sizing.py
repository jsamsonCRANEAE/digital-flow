#!/usr/bin/env python3
"""Tool-to-table stiffness, drive and cutting-force budget for a fixed-bridge, moving-table mill.

Units: mm, N, MPa (N/mm2). Stiffness is printed in N/um. Every input is tagged:
  [S] taken from a published listing or source   [G] geometry we choose
  [A] assumption, to be replaced by a measurement or a datasheet value
"""
import math, random, statistics as st

E_ST, G_ST = 205e3, 79e3          # structural steel
E_CARB = 600e3                    # [A] carbide end mill
KC = {"6061 aluminium": 800., "1018 steel": 2000.}   # [A] effective specific cutting force, N/mm2

def tube(b, t):
    """Square tube: bending I and (thin-wall, closed) torsion J."""
    bi = b - 2*t
    return (b**4 - bi**4)/12, t*(b - t)**3

def series(*k): return 1/sum(1/x for x in k)

def machine(g, k_block, joint, k_spindle, k_support, k_nut):
    """Stiffness (N/mm) at the tool tip for X, Y, Z."""
    Ib, Jb = tube(g["bridge_b"], g["bridge_t"]); Ic, Jc = tube(g["col_b"], g["col_t"])
    L, H, h = g["span"], g["col_h"], g["tip_drop"]       # h: bridge centre down to tool tip
    A_s = math.pi/4*g["screw_root"]**2
    k_screw = series(E_ST*A_s/g["screw_L"], k_support, k_nut)
    # 4 blocks per axis; force F at lever arm h tips a pair of rails spaced s apart
    kx4 = 4*k_block
    tilt = lambda arm, s: 4*k_block*(s/2)**2/arm**2
    c = {}
    # Y (front-back): bridge bends and twists, both columns bend, X and Z blocks tip, table screw stretches
    c["Y"] = {
        "bridge bending": L**3/(192*E_ST*Ib),
        "bridge twist": h**2*L/(4*G_ST*Jb),
        "columns": H**3/(3*E_ST*2*Ic),
        "X-rail blocks": 1/kx4 + 1/tilt(h, g["x_rail_s"]),
        "Z-rail blocks": 1/kx4 + 1/tilt(g["z_over"], g["z_block_s"]),
        "table screw": 1/k_screw}
    # X (left-right): columns sway as a portal, Z blocks tip sideways, X screw stretches
    c["X"] = {
        "columns (portal sway)": H**3/(24*E_ST*Ic),
        "X-rail blocks": 1/tilt(h, g["x_block_s"]),
        "Z-rail blocks": 1/kx4 + 1/tilt(g["z_over"], g["z_block_s"]),
        "Y-table blocks": 1/kx4 + 1/tilt(g["part_h"], g["y_rail_s"]),
        "X screw": 1/k_screw}
    c["Z"] = {
        "bridge bending": L**3/(192*E_ST*Ib),
        "bridge twist (offset)": g["tip_out"]**2*L/(4*G_ST*Jb),
        "X-rail blocks": 1/kx4 + 1/tilt(g["tip_out"], g["x_rail_s"]),
        "Y-table blocks": 1/kx4,
        "Z screw": 1/k_screw}
    for a in c:
        c[a]["bolted joints"] = joint
        if a != "Z": c[a]["spindle bearings"] = 1/k_spindle
    return c

GEOM = dict(bridge_b=152.4, bridge_t=9.5, col_b=152.4, col_t=9.5, span=620., col_h=330., tip_drop=190.,
            tip_out=150., x_rail_s=120., x_block_s=170., z_over=130., z_block_s=130., part_h=110.,
            y_rail_s=260., screw_root=16.9, screw_L=450.)   # [G]
SMALL = dict(GEOM, bridge_b=101.6, bridge_t=6.35, col_b=101.6, col_t=6.35, x_rail_s=80., x_block_s=110.,
             z_block_s=90., screw_root=12.9)

# As drawn in the 3D design: longer reach from the bridge to the spindle, 25 mm X rails, 16 mm Z screw
DRAWN = dict(GEOM, span=620., col_h=447., tip_drop=222., tip_out=261., x_rail_s=120., x_block_s=174.,
             z_over=205., z_block_s=150., part_h=100., y_rail_s=300., screw_L=500.)
DRAWN_LIGHT = dict(DRAWN, bridge_t=6.35, col_t=6.35)     # same frame in 1/4 in wall tube

def tool_k(d, stick): return 3*E_CARB*(math.pi*(0.8*d)**4/64)/stick**3

def show(name, g):
    # [A] mid-range inputs: 180 N/um per HGH20 block, 60 N/um spindle, 80 support, 150 nut
    c = machine(g, 180e3, 1/250e3, 60e3, 80e3, 150e3)
    print(f"\n== {name}")
    for a, parts in c.items():
        tot = sum(parts.values())
        print(f"  {a}: {1/tot/1e3:5.1f} N/um   " + ", ".join(f"{k} {v/tot:.0%}" for k, v in sorted(parts.items(), key=lambda q: -q[1])[:4]))
    random.seed(1); r = {a: [] for a in "XYZ"}
    for _ in range(4000):
        m = machine(g, random.uniform(100, 230)*1e3, 1/(random.uniform(100, 400)*1e3), random.uniform(30, 90)*1e3,
                    random.uniform(50, 110)*1e3, random.uniform(90, 200)*1e3)
        for a in r: r[a].append(1/sum(m[a].values())/1e3)
    for a in r:
        q = st.quantiles(r[a], n=20); print(f"     {a} 90% range {q[0]:.1f} to {q[-1]:.1f} N/um")
    return c

if __name__ == "__main__":
    print("End mill alone:", ", ".join(f"{d} mm @ {s} mm stick-out {tool_k(d,s)/1e3:.1f} N/um" for d, s in [(6,20),(8,25),(12,32)]))
    show("4x4x1/4 in tube, SFU1605, narrow rails", SMALL)
    best = show("6x6x3/8 in tube, SFU2005, wide rails", GEOM)
    best = show("As drawn, 6x6x3/8 in tube", DRAWN)
    show("As drawn, but 6x6x1/4 in tube", DRAWN_LIGHT)
    kY = 1/sum(best["Y"].values())
    # Static model only: edge rubbing and chatter are in ../twin, which predicts chatter for a 6 mm deep, 1.5 mm wide cut
    print("\n== Cuts (mean tangential force = kc * MRR / cutting speed)")
    for mat, d, n, z, fz, ap, ae in [("6061 aluminium",6,18000,3,.04,5,.6),("6061 aluminium",6,18000,3,.02,6,.2),
                                     ("1018 steel",6,7000,4,.025,3,.4),("1018 steel",6,7000,4,.015,6,.1)]:
        feed = n*z*fz; mrr = ap*ae*feed; P = KC[mat]*mrr/60e3; T = P/(2*math.pi*n/60)
        # peak force per tooth: chip thickness at exit of the cut for radial engagement ae
        hmax = fz*2*math.sqrt(ae/d*(1-ae/d)); teeth = max(1, z*math.acos(1-2*ae/d)/(2*math.pi))
        F = KC[mat]*ap*hmax*teeth
        k = series(kY, tool_k(d, 2.8*d+3))
        print(f"  {mat:15s} D{d} {n} rpm feed {feed:.0f} mm/min MRR {mrr/1e3:5.1f} cm3/min  {P:4.0f} W  {T:.2f} N.m  peak {F:4.0f} N  tip moves {F/k*1e3:4.0f} um")
    print("\n== Drives")
    T_hold, lead, eff = 3.0, 5., .9                      # [S] 3 N.m kit, 5 mm lead; [A] efficiency
    for rpm, T in [(0,3.0),(600,1.6),(1000,1.0)]:         # [A] torque fall-off
        print(f"  {rpm*lead:5.0f} mm/min: thrust {2*math.pi*eff*T/(lead/1e3):5.0f} N")
    m = 18.                                                # [A] moving head mass, kg
    print(f"  Head {m:.0f} kg back-drives the Z screw with {m*9.81*lead/1e3/(2*math.pi)*eff:.2f} N.m when power is lost -> needs a brake or counterbalance")
    print(f"  Spindle rated torque 1.5 kW @ 400 Hz 2-pole = {1500/(2*math.pi*400):.2f} N.m (120 V, ER11); 2.2 kW at 240 V would give {2200/(2*math.pi*400):.2f}")
