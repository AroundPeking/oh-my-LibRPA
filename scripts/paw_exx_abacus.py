#!/usr/bin/env python3
"""
paw_exx_abacus.py — General PAW One-Center Exchange (CVX + AE-PS VV) Post-Processor
for ABACUS + LibRPA G0W0 / QSGW / Delta-ST GW calculations.

Supports:
  - Arbitrary elements (Z = 1..86) with ONCV / SG15 / PD04 / FR-ONCV .upf files
  - Automatic core/valence shell partitioning from UPF z_valence
  - Automatic orbital index mapping from ABACUS STRU + .orb files
  - nspin = 1 (unpolarized), nspin = 2 (collinear spin), nspin = 4 (SOC / noncollinear)
  - Outputs vxc_out_paw.dat (V_xc^eff = V_xc^PBE - dSx_PAW) directly consumable by LibRPA

Usage:
  python3 paw_exx_abacus.py --scf-dir ./scf --out ./librpa/vxc_out_paw.dat
  python3 paw_exx_abacus.py --scf-dir ./scf --in-place   # backs up vxc_out.dat -> vxc_out_pbe.dat
  python3 paw_exx_abacus.py --upf Cu_ONCV_PBE-1.0.upf Cl_ONCV_PBE-1.0.upf  # atomic table only
"""
import argparse
import json
import math
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import numpy as np

HA_TO_EV = 27.211386245988
RY_TO_EV = 13.605693122994
C_AU = 137.035999084

# Atomic number map (Z = 1..86)
ELEM_TO_Z = {
    "H": 1, "He": 2, "Li": 3, "Be": 4, "B": 5, "C": 6, "N": 7, "O": 8, "F": 9, "Ne": 10,
    "Na": 11, "Mg": 12, "Al": 13, "Si": 14, "P": 15, "S": 16, "Cl": 17, "Ar": 18,
    "K": 19, "Ca": 20, "Sc": 21, "Ti": 22, "V": 23, "Cr": 24, "Mn": 25, "Fe": 26,
    "Co": 27, "Ni": 28, "Cu": 29, "Zn": 30, "Ga": 31, "Ge": 32, "As": 33, "Se": 34,
    "Br": 35, "Kr": 36, "Rb": 37, "Sr": 38, "Y": 39, "Zr": 40, "Nb": 41, "Mo": 42,
    "Tc": 43, "Ru": 44, "Rh": 45, "Pd": 46, "Ag": 47, "Cd": 48, "In": 49, "Sn": 50,
    "Sb": 51, "Te": 52, "I": 53, "Xe": 54, "Cs": 55, "Ba": 56, "La": 57, "Ce": 58,
    "Pr": 59, "Nd": 60, "Pm": 61, "Sm": 62, "Eu": 63, "Gd": 64, "Tb": 65, "Dy": 66,
    "Ho": 67, "Er": 68, "Tm": 69, "Yb": 70, "Lu": 71, "Hf": 72, "Ta": 73, "W": 74,
    "Re": 75, "Os": 76, "Ir": 77, "Pt": 78, "Au": 79, "Hg": 80, "Tl": 81, "Pb": 82,
    "Bi": 83, "Po": 84, "At": 85, "Rn": 86,
}

# Standard Aufbau filling order for neutral atoms
AUFBAU_ORDER = [
    (1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (4, 0), (3, 2), (4, 1),
    (5, 0), (4, 2), (5, 1), (6, 0), (4, 3), (5, 2), (6, 1), (7, 0),
    (5, 3), (6, 2), (7, 1),
]

# Ground-state configuration overrides for d/f exceptions (list of (n, l, occ) beyond Aufbau)
CONFIG_OVERRIDES = {
    24: {(3, 2): 5.0, (4, 0): 1.0},   # Cr
    29: {(3, 2): 10.0, (4, 0): 1.0},  # Cu
    41: {(4, 2): 4.0, (5, 0): 1.0},   # Nb
    42: {(4, 2): 5.0, (5, 0): 1.0},   # Mo
    44: {(4, 2): 7.0, (5, 0): 1.0},   # Ru
    45: {(4, 2): 8.0, (5, 0): 1.0},   # Rh
    46: {(4, 2): 10.0, (5, 0): 0.0},  # Pd
    47: {(4, 2): 10.0, (5, 0): 1.0},  # Ag
    57: {(5, 2): 1.0, (4, 3): 0.0},   # La
    58: {(4, 3): 1.0, (5, 2): 1.0},   # Ce
    64: {(4, 3): 7.0, (5, 2): 1.0},   # Gd
    78: {(5, 2): 9.0, (6, 0): 1.0},   # Pt
    79: {(5, 2): 10.0, (6, 0): 1.0},  # Au
}


def get_neutral_atom_shells(Z, z_val):
    """
    Build (shells, val_shells) for an atom of atomic number Z with UPF z_valence = z_val.
    Returns:
      shells: list of (n, l, occ, is_core)
      val_shells: list of (n_ae, l, occ, ps_idx)
    """
    rem = float(Z)
    occ_map = {}
    for n, l in AUFBAU_ORDER:
        if rem <= 0:
            break
        cap = float(2 * (2 * l + 1))
        take = min(cap, rem)
        occ_map[(n, l)] = take
        rem -= take
    if Z in CONFIG_OVERRIDES:
        for nl, val in CONFIG_OVERRIDES[Z].items():
            if val > 0:
                occ_map[nl] = val
            else:
                occ_map.pop(nl, None)
    assert abs(sum(occ_map.values()) - Z) < 1e-6, f"Config electron count mismatch for Z={Z}"

    # Order shells by (n, l) energy-like order: deeper shells first, outer shells last.
    # For partitioning core vs valence, sort by principal quantum number n, then l.
    # Note: e.g. for Cu (Z=29, z_val=19): core = 1s(2)+2s(2)+2p(6)=10, val = 3s(2)+3p(6)+3d(10)+4s(1)=19.
    # For Ga (Z=31, z_val=13): core = 1s..3p(18), val = 3d(10)+4s(2)+4p(1)=13.
    # Standard sorting by (n, l) naturally puts 1s, 2s, 2p, 3s, 3p, 3d, 4s, 4p, 4d, 4f, 5s...
    ordered = sorted(occ_map.items(), key=lambda kv: (kv[0][0], kv[0][1]))
    n_core_target = round(Z - z_val)

    # Accumulate from deepest shells until sum == n_core_target
    core_set = set()
    acc = 0
    for (n, l), occ in ordered:
        if acc + round(occ) <= n_core_target:
            core_set.add((n, l))
            acc += round(occ)
        else:
            break

    # Fallback: try Aufbau order if (n, l) order didn't hit exact n_core_target (e.g. 4f core with 5s5p valence)
    if acc != n_core_target:
        core_set = set()
        acc = 0
        for n, l in AUFBAU_ORDER:
            if (n, l) not in occ_map:
                continue
            occ = occ_map[(n, l)]
            if acc + round(occ) <= n_core_target:
                core_set.add((n, l))
                acc += round(occ)
            else:
                break

    if acc != n_core_target:
        raise ValueError(
            f"Could not automatically partition Z={Z}, z_val={z_val} (n_core={n_core_target}); "
            f"got core={acc} from shells={ordered}"
        )

    shells = []
    val_by_l = {}
    for (n, l), occ in ordered:
        is_core = (n, l) in core_set
        shells.append((n, l, occ, is_core))
        if not is_core:
            val_by_l.setdefault(l, []).append((n, occ))

    val_shells = []
    for l in sorted(val_by_l):
        for ps_idx, (n_ae, occ) in enumerate(sorted(val_by_l[l])):
            val_shells.append((n_ae, l, occ, ps_idx))
    val_shells.sort(key=lambda x: (x[0], x[1]))
    return shells, val_shells


def wigner3j_zero_sq(l1, k, l2):
    """Exact (l1 k l2; 0 0 0)^2."""
    if k < abs(l1 - l2) or k > l1 + l2:
        return 0.0
    g = l1 + k + l2
    if g % 2 != 0:
        return 0.0
    p = g // 2
    num = math.factorial(2 * p - 2 * l1) * math.factorial(2 * p - 2 * k) * math.factorial(2 * p - 2 * l2)
    den = math.factorial(2 * p + 1)
    tri = num / den
    fac = math.factorial(p) / (math.factorial(p - l1) * math.factorial(p - k) * math.factorial(p - l2))
    return tri * (fac ** 2)


def pbe_vxc_radial(r, rho):
    """Spin-unpolarized PBE (1996) V_xc(r) in Hartree on radial grid r (bohr)."""
    eps = 1e-30
    n = np.maximum(rho, eps)
    dn_dr = np.gradient(n, r, edge_order=2)
    kf = (3.0 * np.pi ** 2 * n) ** (1.0 / 3.0)
    ex_lda = -3.0 / (4.0 * np.pi) * kf

    kappa = 0.804
    mu = 0.2195149727645171
    s = np.abs(dn_dr) / np.maximum(2.0 * kf * n, eps)
    s2 = s * s
    denom = 1.0 + (mu / kappa) * s2
    Fx = 1.0 + kappa - kappa / denom
    dFx_ds = 2.0 * mu * s / (denom * denom)

    dex_dn = (4.0 / 3.0) * ex_lda * (Fx - s * dFx_ds)
    dex_dgrad = ex_lda * dFx_ds / np.maximum(2.0 * kf, eps) * np.sign(dn_dr)
    div_x = np.gradient(r * r * dex_dgrad, r, edge_order=2) / np.maximum(r * r, eps)
    vx = dex_dn - div_x

    rs = (3.0 / (4.0 * np.pi * n)) ** (1.0 / 3.0)
    A, a1 = 0.0310907, 0.21370
    b1, b2, b3, b4 = 7.5957, 3.5876, 1.6382, 0.49294
    rs12 = np.sqrt(rs)
    rs32 = rs * rs12
    rs2 = rs * rs
    Q0 = -2.0 * A * (1.0 + a1 * rs)
    Q1 = 2.0 * A * (b1 * rs12 + b2 * rs + b3 * rs32 + b4 * rs2)
    Q1p = A * (b1 / rs12 + 2.0 * b2 + 3.0 * b3 * rs12 + 4.0 * b4 * rs)
    log_arg = 1.0 + 1.0 / Q1
    ec_lda = Q0 * np.log(log_arg)
    dec_drs = -2.0 * A * a1 * np.log(log_arg) - Q0 * Q1p / (Q1 * Q1 + Q1)
    dec_dn_lda = dec_drs * (-rs / (3.0 * n))

    gamma = 0.031090690869654895
    beta = 0.06672455060314922
    ks = np.sqrt(4.0 * kf / np.pi)
    t = np.abs(dn_dr) / np.maximum(2.0 * ks * n, eps)
    t2 = t * t
    arg_exp = np.clip(-ec_lda / gamma, 1e-12, 500.0)
    expm1_val = np.expm1(arg_exp)
    Ap = (beta / gamma) / expm1_val
    At2 = Ap * t2
    num_H = 1.0 + At2
    den_H = 1.0 + At2 + At2 * At2
    B_H = (beta / gamma) * t2 * (num_H / den_H)
    H = gamma * np.log(1.0 + B_H)

    dB_dt = (beta / gamma) * 2.0 * t * (1.0 + 2.0 * At2) / (den_H * den_H)
    dH_dt = gamma * dB_dt / (1.0 + B_H)
    dB_dAp = -(beta / gamma) * (t2 * t2) * At2 * (2.0 + At2) / (den_H * den_H)
    dAp_dec = (Ap * Ap / beta) * np.exp(arg_exp)
    dH_dec = gamma * dB_dAp * dAp_dec / (1.0 + B_H)

    ec_tot = ec_lda + H
    dec_tot_dn = ec_tot + n * ((1.0 + dH_dec) * dec_dn_lda + dH_dt * (-7.0 / 6.0 * t / n))
    dec_dgrad = n * dH_dt / np.maximum(2.0 * ks * n, eps) * np.sign(dn_dr)
    div_c = np.gradient(r * r * dec_dgrad, r, edge_order=2) / np.maximum(r * r, eps)
    vc = dec_tot_dn - div_c

    vxc = vx + vc
    return np.where(rho < 1e-18, 0.0, vxc)


def hartree_potential_radial(r, dr_wt, rho):
    f1 = 4.0 * np.pi * (r * r) * rho * dr_wt
    f2 = 4.0 * np.pi * r * rho * dr_wt
    c1 = np.cumsum(f1) - 0.5 * f1
    c2 = np.sum(f2) - (np.cumsum(f2) - 0.5 * f2)
    return c1 / r + c2


def slater_gk(r, dr_wt, ua, ub, k):
    prod = ua * ub
    if k == 0:
        f1 = prod * dr_wt
        f2 = prod / r * dr_wt
        c1 = np.cumsum(f1) - 0.5 * f1
        c2 = np.sum(f2) - (np.cumsum(f2) - 0.5 * f2)
        yk = c1 / r + c2
    else:
        # Scale r to avoid overflow for large k (f orbitals k=6)
        r_scale = np.max(r)
        rs = r / r_scale
        rk = rs ** k
        f1 = prod * rk * dr_wt
        f2 = prod / (rk * rs) * dr_wt
        c1 = np.cumsum(f1) - 0.5 * f1
        c2 = np.sum(f2) - (np.cumsum(f2) - 0.5 * f2)
        yk = (c1 / (rk * rs) + c2 * rk) / r_scale
    return float(np.sum(prod * yk * dr_wt))


def solve_radial_zora_channel(r, dx, V, l, n_eigs):
    N = len(r)
    A = 0.5 / (1.0 - V / (2.0 * C_AU ** 2))
    r_mid = np.sqrt(r[:-1] * r[1:])
    A_mid = 0.5 * (A[:-1] + A[1:])
    c_mid = (A_mid / r_mid) / dx
    w = r * dx
    sw = np.sqrt(w)

    diag_K = np.zeros(N)
    diag_K[:-1] += c_mid
    diag_K[1:] += c_mid
    diag_K[0] += (A[0] / r[0]) / dx
    diag_K[-1] += (A[-1] / r[-1]) / dx

    dA_dr = np.gradient(A, r, edge_order=2)
    V_eff = dA_dr / r + l * (l + 1) * A / (r * r) + V

    diag = diag_K / w + V_eff
    off = -c_mid / (sw[:-1] * sw[1:])
    H = np.diag(diag) + np.diag(off, 1) + np.diag(off, -1)
    evals, evecs = np.linalg.eigh(H)
    u_list = []
    for k in range(n_eigs):
        u = evecs[:, k] / sw
        u = u / np.sqrt(np.sum(u * u * w))
        if u[np.argmax(np.abs(u))] < 0:
            u = -u
        u_list.append(u)
    return evals[:n_eigs], u_list


def solve_ae_atom_pbe(Z, shells, N=700, r0=1e-5, rmax=35.0):
    x = np.linspace(np.log(r0), np.log(rmax), N)
    dx = x[1] - x[0]
    r = np.exp(x)
    dr_wt = r * dx

    V = -Z / r * np.exp(-0.5 * (Z ** (1.0 / 3.0)) * r) - 1.0 / np.maximum(r, 0.5)
    V = np.minimum(V, -1.0 / r)

    l_max = max(l for _, l, _, _ in shells)
    l_nmax = {l: max(n - l for n, ll, _, _ in shells if ll == l) for l in range(l_max + 1)}

    mix = 0.25
    for it in range(160):
        orb_e, orb_u = {}, {}
        rho = np.zeros(N)
        for l in range(l_max + 1):
            ev, us = solve_radial_zora_channel(r, dx, V, l, l_nmax[l])
            for idx in range(l_nmax[l]):
                n_q = l + 1 + idx
                orb_e[(n_q, l)] = ev[idx]
                orb_u[(n_q, l)] = us[idx]
        for n_q, l, occ, _ in shells:
            rho += occ * (orb_u[(n_q, l)] ** 2) / (4.0 * np.pi * r * r)
        VH = hartree_potential_radial(r, dr_wt, rho)
        Vxc = pbe_vxc_radial(r, rho)
        V_new = -Z / r + VH + Vxc
        err = np.max(np.abs(V_new - V) * r)
        V = (1.0 - mix) * V + mix * V_new
        if err < 1e-7 and it > 15:
            break
    return r, dr_wt, orb_e, orb_u, rho, Vxc


def parse_upf(path):
    """Parse UPF v2 XML (supports both scalar-relativistic and FR-ONCV SOC UPFs)."""
    with open(path, "r") as f:
        text = f.read()
    text = text.replace("&", "&amp;")
    root = ET.fromstring(text)
    hdr = root.find("PP_HEADER")
    elem = hdr.attrib["element"].strip()
    z_val = float(hdr.attrib["z_valence"])
    has_so = hdr.attrib.get("has_so", "F").strip().upper().startswith("T")

    mesh = root.find("PP_MESH")
    r = np.fromstring(mesh.find("PP_R").text, sep=" ")
    rab = np.fromstring(mesh.find("PP_RAB").text, sep=" ")
    vloc_ha = 0.5 * np.fromstring(root.find("PP_LOCAL").text, sep=" ")

    nl = root.find("PP_NONLOCAL")
    betas = []
    for child in nl:
        if child.tag.startswith("PP_BETA."):
            l = int(child.attrib["angular_momentum"])
            vals = np.fromstring(child.text, sep=" ")
            if len(vals) < len(r):
                vals = np.pad(vals, (0, len(r) - len(vals)))
            betas.append((l, vals[:len(r)]))
    dij_node = nl.find("PP_DIJ")
    nb = len(betas)
    dij_ha = 0.5 * np.fromstring(dij_node.text, sep=" ").reshape((nb, nb))

    # Optional spin-orbit j values for FR-ONCV UPFs
    j_list = None
    if has_so:
        so_node = root.find("PP_SPIN_ORB")
        if so_node is not None:
            j_list = []
            for child in so_node:
                if child.tag.startswith("PP_RELBETA."):
                    j_list.append(float(child.attrib["jjj"]))
            if len(j_list) != nb:
                j_list = None

    return elem, z_val, has_so, j_list, r, rab, vloc_ha, betas, dij_ha


def solve_ps_atom_pbe(upf_path, val_shells, rmax=35.0):
    """Solve PBE pseudo-atom using exact ONCV/FR-ONCV UPF local + KB projectors."""
    elem, z_val, has_so, j_list, r_upf, _, vloc_upf, betas_upf, dij_ha = parse_upf(upf_path)

    # Hybrid grid: fine inside UPF cutoff (<= 6 bohr), geometric tail to rmax
    idx_cut = int(np.searchsorted(r_upf, 6.0))
    step = max(1, idx_cut // 300)
    start = 1 if r_upf[0] < 1e-12 else 0
    r1 = r_upf[start:idx_cut:step]
    r2 = np.geomspace(r1[-1] + (r1[-1] - r1[-2]), rmax, 250)
    r = np.concatenate([r1, r2])
    N = len(r)

    dr_wt = np.zeros(N)
    dr_wt[0] = 0.5 * (r[1] - r[0]) + r[0]
    dr_wt[-1] = 0.5 * (r[-1] - r[-2])
    dr_wt[1:-1] = 0.5 * (r[2:] - r[:-2])

    vloc = np.interp(r, r_upf, vloc_upf, right=-z_val / r[-1])
    mask_ext = r > r_upf[-1]
    vloc[mask_ext] = -z_val / r[mask_ext]

    betas_by_l = {}
    for idx_b, (l_b, b_arr) in enumerate(betas_upf):
        b_interp = np.interp(r, r_upf, b_arr, left=0.0, right=0.0)
        b_interp[r > r_upf[-1]] = 0.0
        # For FR-ONCV (has_so=True), weight each j-channel by (2j+1)/(2*(2l+1)) to form scalar-rel average
        wt_j = 1.0
        if has_so and j_list is not None and l_b > 0:
            wt_j = (2.0 * j_list[idx_b] + 1.0) / (2.0 * (2 * l_b + 1))
        betas_by_l.setdefault(l_b, []).append((idx_b, b_interp, wt_j))

    dr_mid = np.diff(r)
    c_mid = 0.5 / dr_mid
    sw = np.sqrt(dr_wt)
    diag_K = np.zeros(N)
    diag_K[:-1] += c_mid
    diag_K[1:] += c_mid
    diag_K[0] += 0.5 / r[0]
    diag_K[-1] += 0.5 / (r[-1] - r[-2])
    T_base = (
        np.diag(diag_K / dr_wt)
        + np.diag(-c_mid / (sw[:-1] * sw[1:]), 1)
        + np.diag(-c_mid / (sw[:-1] * sw[1:]), -1)
    )

    Vnl_by_l = {}
    for l_b, blist in betas_by_l.items():
        idxs = [i for i, _, _ in blist]
        wts = np.array([wt for _, _, wt in blist])
        B = np.array([b * sw for _, b, _ in blist])
        D_sub = dij_ha[np.ix_(idxs, idxs)] * np.sqrt(np.outer(wts, wts))
        Vnl_by_l[l_b] = B.T @ D_sub @ B

    V_scr = (z_val - 1.0) / np.maximum(r, 1.0) * (1.0 - np.exp(-r))
    V_tot = vloc + V_scr

    l_max = max(l for _, l, _, _ in val_shells)
    l_nmax = {l: max(pi + 1 for _, ll, _, pi in val_shells if ll == l) for l in range(l_max + 1)}

    mix = 0.25
    for it in range(160):
        orb_e, orb_u = {}, {}
        rho = np.zeros(N)
        for l in range(l_max + 1):
            H = T_base + np.diag(l * (l + 1) / (2.0 * r * r) + V_tot)
            if l in Vnl_by_l:
                H = H + Vnl_by_l[l]
            ev, vecs = np.linalg.eigh(H)
            for pi in range(l_nmax[l]):
                u = vecs[:, pi] / sw
                u = u / np.sqrt(np.sum(u * u * dr_wt))
                if u[np.argmax(np.abs(u))] < 0:
                    u = -u
                orb_e[(l, pi)] = ev[pi]
                orb_u[(l, pi)] = u
        for n_ae, l, occ, pi in val_shells:
            rho += occ * (orb_u[(l, pi)] ** 2) / (4.0 * np.pi * r * r)
        VH = hartree_potential_radial(r, dr_wt, rho)
        Vxc = pbe_vxc_radial(r, rho)
        V_new = vloc + VH + Vxc
        err = np.max(np.abs(V_new - V_tot))
        V_tot = (1.0 - mix) * V_tot + mix * V_new
        if err < 1e-8 and it > 15:
            break
    return r, dr_wt, orb_e, orb_u, rho, Vxc


def compute_element_paw_table(upf_path, verbose=True):
    """Compute atomic one-center PAW exchange corrections (eV) for a single UPF file."""
    elem, z_val, has_so, _, _, _, _, _, _ = parse_upf(upf_path)
    if elem not in ELEM_TO_Z:
        raise ValueError(f"Unsupported element '{elem}' in {upf_path}")
    Z = ELEM_TO_Z[elem]
    shells, val_shells = get_neutral_atom_shells(Z, z_val)

    r_ae, w_ae, e_ae, u_ae, _, vxc_ae_tot = solve_ae_atom_pbe(Z, shells)
    r_ps, w_ps, e_ps, u_ps, _, vxc_ps_val = solve_ps_atom_pbe(upf_path, val_shells)

    rho_ae_val = np.zeros_like(r_ae)
    for n_q, l, occ, is_core in shells:
        if not is_core:
            rho_ae_val += occ * (u_ae[(n_q, l)] ** 2) / (4.0 * np.pi * r_ae * r_ae)
    vxc_ae_val = pbe_vxc_radial(r_ae, rho_ae_val)

    if verbose:
        so_tag = " [FR-ONCV SOC]" if has_so else ""
        print(f"\n=== {elem} (Z={Z}, z_val={z_val:.1f}{so_tag}) : {os.path.basename(upf_path)} ===")
        core_str = " ".join(f"{n}{'spdf'[l]}{int(o)}" for n, l, o, c in shells if c)
        val_str = " ".join(f"{n}{'spdf'[l]}{int(o)}" for n, l, o, c in shells if not c)
        print(f"  Core: [{core_str or 'none'}]  |  Valence: [{val_str}]")
        print(f"  {'Shell':<6} {'E_AE(Ha)':>10} {'E_PS(Ha)':>10} {'dE(meV)':>8} | {'dSx_cv':>9} {'dSx_vv':>9} {'dSx_PAW(eV)':>12}")

    table = {}
    for n_ae, l, occ, pi in val_shells:
        ua = u_ae[(n_ae, l)]
        up = u_ps[(l, pi)]

        sx_cv = 0.0
        for nc, lc, occ_c, is_core in shells:
            if not is_core:
                continue
            uc = u_ae[(nc, lc)]
            for k in range(abs(l - lc), l + lc + 1):
                w3 = wigner3j_zero_sq(l, k, lc)
                if w3 > 0:
                    sx_cv -= 0.5 * occ_c * w3 * slater_gk(r_ae, w_ae, ua, uc, k)

        sx_ae_vv = 0.0
        for nv, lv, occ_v, is_core in shells:
            if is_core:
                continue
            uv = u_ae[(nv, lv)]
            for k in range(abs(l - lv), l + lv + 1):
                w3 = wigner3j_zero_sq(l, k, lv)
                if w3 > 0:
                    sx_ae_vv -= 0.5 * occ_v * w3 * slater_gk(r_ae, w_ae, ua, uv, k)

        sx_ps_vv = 0.0
        for nv, lv, occ_v, pi_v in val_shells:
            uvp = u_ps[(lv, pi_v)]
            for k in range(abs(l - lv), l + lv + 1):
                w3 = wigner3j_zero_sq(l, k, lv)
                if w3 > 0:
                    sx_ps_vv -= 0.5 * occ_v * w3 * slater_gk(r_ps, w_ps, up, uvp, k)

        dvxc_cv_m = float(np.sum(ua * ua * (vxc_ae_tot - vxc_ae_val) * w_ae))
        vxc_ae_val_m = float(np.sum(ua * ua * vxc_ae_val * w_ae))
        vxc_ps_val_m = float(np.sum(up * up * vxc_ps_val * w_ps))

        dsx_cv_ev = (sx_cv - dvxc_cv_m) * HA_TO_EV
        dsx_vv_ev = ((sx_ae_vv - vxc_ae_val_m) - (sx_ps_vv - vxc_ps_val_m)) * HA_TO_EV
        dsx_paw_ev = dsx_cv_ev + dsx_vv_ev

        ea, ep = e_ae[(n_ae, l)], e_ps[(l, pi)]
        de_mev = (ep - ea) * HA_TO_EV * 1000.0
        if verbose:
            print(f"  {n_ae}{'spdf'[l]:<5} {ea:10.5f} {ep:10.5f} {de_mev:+8.1f} | {dsx_cv_ev:+9.4f} {dsx_vv_ev:+9.4f} {dsx_paw_ev:+12.4f}")

        table.setdefault(l, []).append({
            "n_ae": n_ae,
            "l": l,
            "occ": occ,
            "e_ae_ev": ea * HA_TO_EV,
            "dsx_cv": dsx_cv_ev,
            "dsx_vv": dsx_vv_ev,
            "dsx_paw": dsx_paw_ev,
        })

    # Sort channels within each l by energy (deepest semicore first, valence last)
    for l in table:
        table[l].sort(key=lambda x: x["e_ae_ev"])
    return elem, table


def parse_orb_l_counts(orb_path):
    """Parse ABACUS .orb header -> list of (l, n_zeta) in ABACUS basis order."""
    l_map = {"S": 0, "P": 1, "D": 2, "F": 3, "G": 4}
    counts = []
    with open(orb_path, "r") as f:
        for line in f:
            m = re.match(r"\s*Number of ([SPDFG])orbital-->\s*(\d+)", line)
            if m:
                l_val = l_map[m.group(1)]
                nz = int(m.group(2))
                if nz > 0:
                    counts.append((l_val, nz))
    counts.sort(key=lambda x: x[0])
    return counts


def parse_stru(stru_path, pseudo_dir="", orbital_dir=""):
    """Parse ABACUS STRU -> list of species dicts with upf_path, orb_path, natoms."""
    with open(stru_path, "r") as f:
        raw_lines = f.readlines()

    # Strip comments
    lines = []
    for l in raw_lines:
        l = re.split(r"[#//]", l)[0].strip()
        if l:
            lines.append(l)

    species = []
    orb_files = []
    natoms_map = {}

    i = 0
    while i < len(lines):
        tok = lines[i].upper()
        if tok == "ATOMIC_SPECIES":
            i += 1
            while i < len(lines) and lines[i].upper() not in (
                "NUMERICAL_ORBITAL", "LATTICE_CONSTANT", "LATTICE_VECTORS", "ATOMIC_POSITIONS"
            ):
                p = lines[i].split()
                if len(p) >= 3:
                    species.append({"label": p[0], "upf": os.path.join(pseudo_dir, p[2])})
                i += 1
            continue
        elif tok == "NUMERICAL_ORBITAL":
            i += 1
            while i < len(lines) and lines[i].upper() not in (
                "LATTICE_CONSTANT", "LATTICE_VECTORS", "ATOMIC_POSITIONS", "ATOMIC_SPECIES"
            ):
                orb_files.append(os.path.join(orbital_dir, lines[i].split()[0]))
                i += 1
            continue
        elif tok == "ATOMIC_POSITIONS":
            i += 2  # skip coord type (Direct/Cartesian)
            while i < len(lines):
                lbl = lines[i].split()[0]
                if i + 2 < len(lines):
                    na = int(lines[i + 2].split()[0])
                    natoms_map[lbl] = natoms_map.get(lbl, 0) + na
                    i += 3 + na
                else:
                    break
            continue
        i += 1

    assert len(species) == len(orb_files), f"Species ({len(species)}) != orbitals ({len(orb_files)}) in {stru_path}"
    for sp, orb in zip(species, orb_files):
        sp["orb"] = orb
        sp["natoms"] = natoms_map[sp["label"]]
        sp["l_counts"] = parse_orb_l_counts(orb)
    return species


def parse_input_dirs(scf_dir):
    """Read pseudo_dir, orbital_dir, suffix, nspin from ABACUS INPUT."""
    cfg = {"pseudo_dir": scf_dir, "orbital_dir": scf_dir, "suffix": "ABACUS", "nspin": 1}
    inp = os.path.join(scf_dir, "INPUT")
    if not os.path.exists(inp):
        return cfg
    with open(inp) as f:
        for line in f:
            line = line.split("#")[0].strip()
            if not line:
                continue
            p = line.split()
            if len(p) >= 2:
                k, v = p[0].lower(), p[1]
                if k == "pseudo_dir":
                    cfg["pseudo_dir"] = v if os.path.isabs(v) else os.path.join(scf_dir, v)
                elif k == "orbital_dir":
                    cfg["orbital_dir"] = v if os.path.isabs(v) else os.path.join(scf_dir, v)
                elif k == "suffix":
                    cfg["suffix"] = v
                elif k == "nspin":
                    cfg["nspin"] = int(v)
    return cfg


def parse_abacus_csr_R(path, is_complex=False):
    """Parse ABACUS commented CSR real-space matrix (supports real and nspin=4 complex)."""
    with open(path, "r") as f:
        lines = f.readlines()
    dim, nR = None, None
    idx = 0
    while idx < len(lines):
        s = lines[idx].strip()
        if "number of localized basis" in s:
            dim = int(s.split()[0])
        elif "number of Bravais lattice vector R" in s:
            nR = int(s.split()[0])
        elif s.startswith("# CSR values"):
            idx -= 1
            break
        idx += 1
    assert dim is not None and nR is not None, f"Failed to parse CSR header: {path}"

    dtype = np.complex128 if is_complex else np.float64
    blocks = []
    for _ in range(nR):
        while idx < len(lines) and (not lines[idx].strip() or lines[idx].strip().startswith("#")):
            idx += 1
        hdr = lines[idx].strip().split()
        R = (int(hdr[0]), int(hdr[1]), int(hdr[2]))
        nnz = int(hdr[3])
        idx += 1
        while idx < len(lines) and not lines[idx].strip().startswith("# CSR values"):
            idx += 1
        idx += 1
        vals = []
        while idx < len(lines) and not lines[idx].strip().startswith("# CSR column indices"):
            toks = lines[idx].strip().split()
            for t in toks:
                if "," in t:
                    # ABACUS complex CSR format: (re,im)
                    t_clean = t.strip("()")
                    re_s, im_s = t_clean.split(",")
                    vals.append(complex(float(re_s), float(im_s)))
                elif is_complex:
                    vals.append(complex(float(t), 0.0))
                else:
                    vals.append(float(t))
            idx += 1
        idx += 1
        cols = []
        while idx < len(lines) and not lines[idx].strip().startswith("# CSR row pointers"):
            toks = lines[idx].strip().split()
            if toks:
                cols.extend(int(x) for x in toks)
            idx += 1
        idx += 1
        rowptr = []
        while idx < len(lines) and len(rowptr) < dim + 1:
            toks = lines[idx].strip().split()
            if toks:
                rowptr.extend(int(x) for x in toks)
            idx += 1
        if nnz == 0:
            continue
        M = np.zeros((dim, dim), dtype=dtype)
        for r_i in range(dim):
            for p in range(rowptr[r_i], rowptr[r_i + 1]):
                M[r_i, cols[p]] = vals[p]
        blocks.append((R, M))
    return dim, blocks


def parse_bz_kfrac(path):
    with open(path, "r") as f:
        lines = f.readlines()
    nk = int(lines[1].split()[0])
    kpts = []
    for i in range(2, 2 + nk):
        t = lines[i].split()
        kpts.append([float(t[2]), float(t[3]), float(t[4])])
    return np.array(kpts)


def parse_vxc_out(path):
    with open(path, "r") as f:
        lines = f.readlines()
    nk = int(lines[0].strip())
    nspin = int(lines[1].strip())
    nb = int(lines[2].strip())
    vxc_ha = np.zeros((nk, nspin, nb), dtype=np.float64)
    vxc_ev = np.zeros((nk, nspin, nb), dtype=np.float64)
    idx = 3
    for ik in range(nk):
        for isp in range(nspin):
            for ib in range(nb):
                t = lines[idx].split()
                vxc_ha[ik, isp, ib] = float(t[0])
                vxc_ev[ik, isp, ib] = float(t[1])
                idx += 1
    return nk, nspin, nb, vxc_ha, vxc_ev


def write_vxc_out(path, vxc_ha, vxc_ev):
    nk, nspin, nb = vxc_ev.shape
    with open(path, "w") as f:
        f.write(f"{nk}\n{nspin}\n{nb}\n")
        for ik in range(nk):
            for isp in range(nspin):
                for ib in range(nb):
                    f.write(f"{vxc_ha[ik, isp, ib]:.16e}\t{vxc_ev[ik, isp, ib]:.16e}\n")


def select_channel_dsx(ch_list, band_e_ev, vbm_e_ev):
    """
    Given sorted atomic channels for angular momentum l (deepest semicore first, valence last),
    select the matching dSx_PAW based on band energy relative to VBM.
    - If len == 1: return ch_list[0]['dsx_paw'] if occupied valence/semicore, else handle naturally.
    - If len >= 2 (e.g. Cu 3s at -114 eV and 4s at -4 eV): split using midpoint energy relative to VBM.
    """
    if not ch_list:
        return 0.0
    if len(ch_list) == 1:
        ch = ch_list[0]
        # If the only channel in this l is a deep semicore shell (e.g. Cu 3p at -70 eV, E_AE < -35 eV),
        # only apply it to semicore bands (E - VBM < -30 eV); unoccupied 4p conduction states get 0.0.
        if ch["e_ae_ev"] < -35.0 and (band_e_ev - vbm_e_ev) > -30.0:
            return 0.0
        return ch["dsx_paw"]
    # Multiple valence/semicore shells in same l (e.g., 3s + 4s): split at E - VBM = -30 eV
    if (band_e_ev - vbm_e_ev) < -30.0:
        return ch_list[0]["dsx_paw"]
    return ch_list[-1]["dsx_paw"]


def main():
    ap = argparse.ArgumentParser(description="General PAW one-center exchange post-processor for ABACUS + LibRPA")
    ap.add_argument("--scf-dir", type=str, default=None, help="ABACUS SCF directory containing INPUT, STRU, OUT.*")
    ap.add_argument("--out", type=str, default=None, help="Output path for vxc_out_paw.dat")
    ap.add_argument("--in-place", action="store_true", help="Backup vxc_out.dat -> vxc_out_pbe.dat and overwrite")
    ap.add_argument("--upf", nargs="+", default=None, help="Standalone mode: print atomic PAW table for given UPF files")
    ap.add_argument("--json-report", type=str, default=None, help="Optional path to save JSON diagnostic report")
    args = ap.parse_args()

    if args.upf:
        report = {}
        for u in args.upf:
            elem, tbl = compute_element_paw_table(u, verbose=True)
            report[elem] = {str(l): chs for l, chs in tbl.items()}
        if args.json_report:
            with open(args.json_report, "w") as f:
                json.dump(report, f, indent=2)
        return

    if not args.scf_dir:
        ap.error("Provide either --scf-dir or --upf")

    cfg = parse_input_dirs(args.scf_dir)
    stru_path = os.path.join(args.scf_dir, "STRU")
    species = parse_stru(stru_path, cfg["pseudo_dir"], cfg["orbital_dir"])

    # 1. Compute atomic PAW exchange table for each species
    paw_tables = {}
    for sp in species:
        elem, tbl = compute_element_paw_table(sp["upf"], verbose=True)
        paw_tables[sp["label"]] = tbl

    # 2. Build spatial NAO index map: list of (species_label, l, [nao_indices])
    nao_groups = []
    cur = 0
    for sp in species:
        for _ in range(sp["natoms"]):
            for l_val, nz in sp["l_counts"]:
                n_orb = nz * (2 * l_val + 1)
                nao_groups.append((sp["label"], l_val, list(range(cur, cur + n_orb))))
                cur += n_orb
    n_nao_spatial = cur
    print(f"\nParsed STRU + .orb: {n_nao_spatial} spatial NAOs across {sum(s['natoms'] for s in species)} atoms.")

    # 3. Load ABACUS CSR matrices, k-points, and vxc_out.dat
    out_abacus = os.path.join(args.scf_dir, f"OUT.{cfg['suffix']}")
    out_librpa = os.path.join(args.scf_dir, "OUT.librpa")
    bz_path = os.path.join(out_librpa, "bz_sampling_out")
    if not os.path.exists(bz_path):
        bz_path = os.path.join(args.scf_dir, "bz_sampling_out")
    vxc_in = os.path.join(out_abacus, "vxc_out.dat")
    if not os.path.exists(vxc_in):
        vxc_in = os.path.join(out_librpa, "vxc_out.dat")

    kpts = parse_bz_kfrac(bz_path)
    nk, nspin_vxc, nb, vxc_ha, vxc_ev = parse_vxc_out(vxc_in)
    assert nk == len(kpts), f"nk mismatch: vxc({nk}) vs bz({len(kpts)})"

    nspin_inp = cfg["nspin"]
    is_soc = (nspin_inp == 4)
    print(f"Detected nspin={nspin_inp} (vxc_out nspin={nspin_vxc}), nk={nk}, nb={nb}, SOC={is_soc}")

    sr_path = os.path.join(out_abacus, "sr_nao.csr")
    dim_s, sr_blocks = parse_abacus_csr_R(sr_path, is_complex=is_soc)
    R_s = np.array([b[0] for b in sr_blocks], dtype=np.float64)
    M_s = np.array([b[1] for b in sr_blocks])

    hr_files = [os.path.join(out_abacus, "hrs1_nao.csr")]
    if nspin_inp == 2:
        hr_files.append(os.path.join(out_abacus, "hrs2_nao.csr"))

    expected_dim = 2 * n_nao_spatial if is_soc else n_nao_spatial
    assert dim_s == expected_dim, f"CSR dim ({dim_s}) != expected ({expected_dim})"

    # Expand orbital groups to spinor indices when is_soc=True (ABACUS nspin=4 interleaves up/dn: 2*mu, 2*mu+1)
    if is_soc:
        proj_groups = [(lbl, l_val, [2 * m for m in idxs] + [2 * m + 1 for m in idxs])
                       for lbl, l_val, idxs in nao_groups]
    else:
        proj_groups = nao_groups

    dsx_paw = np.zeros((nk, nspin_vxc, nb), dtype=np.float64)

    for isp, hr_path in enumerate(hr_files):
        dim_h, hr_blocks = parse_abacus_csr_R(hr_path, is_complex=is_soc)
        assert dim_h == dim_s
        R_h = np.array([b[0] for b in hr_blocks], dtype=np.float64)
        M_h = np.array([b[1] for b in hr_blocks])

        # First pass at k=0 to estimate VBM energy for semicore/valence split
        e_all = np.zeros((nk, dim_h), dtype=np.float64)
        w_all = []
        for ik in range(nk):
            k = kpts[ik]
            Hk = np.tensordot(np.exp(2j * np.pi * (R_h @ k)), M_h, axes=(0, 0))
            Sk = np.tensordot(np.exp(2j * np.pi * (R_s @ k)), M_s, axes=(0, 0))
            Hk = 0.5 * (Hk + Hk.conj().T)
            Sk = 0.5 * (Sk + Sk.conj().T)

            s_ev, s_U = np.linalg.eigh(Sk)
            S_m12 = (s_U / np.sqrt(s_ev)[None, :]) @ s_U.conj().T
            H_orth = S_m12 @ Hk @ S_m12
            H_orth = 0.5 * (H_orth + H_orth.conj().T)
            ev_ry, C_orth = np.linalg.eigh(H_orth)
            e_all[ik] = ev_ry * RY_TO_EV
            # Lowdin weights |C_orth|^2 (sum over all basis functions == 1.0000)
            w_all.append(np.abs(C_orth[:, :nb]) ** 2)

        # Estimate VBM from total valence electrons
        n_elec = sum(sp["natoms"] * parse_upf(sp["upf"])[1] for sp in species)
        n_occ = int(round(n_elec if is_soc else n_elec / 2.0))
        vbm_est = float(np.max(e_all[:, max(0, n_occ - 1)]))

        for ik in range(nk):
            w_mat = w_all[ik]  # (dim, nb)
            for lbl, l_val, idxs in proj_groups:
                w_ch = w_mat[idxs, :].sum(axis=0)  # (nb,)
                ch_list = paw_tables[lbl].get(l_val, [])
                if not ch_list:
                    continue
                for ib in range(nb):
                    dsx_ch = select_channel_dsx(ch_list, e_all[ik, ib], vbm_est)
                    dsx_paw[ik, isp, ib] += w_ch[ib] * dsx_ch

        if n_occ < nb:
            print(f"\n[spin {isp+1}] Gamma (ik=0) PBE VBM={e_all[0, n_occ-1]:.4f}, CBM={e_all[0, n_occ]:.4f} eV")
            print(f"  Gamma dSx_PAW(VBM) = {dsx_paw[0, isp, n_occ-1]:+.4f} eV")
            print(f"  Gamma dSx_PAW(CBM) = {dsx_paw[0, isp, n_occ]:+.4f} eV")
            print(f"  Gamma raw dGap_PAW = {dsx_paw[0, isp, n_occ] - dsx_paw[0, isp, n_occ-1]:+.4f} eV")

    # 4. Write Vxc_eff = Vxc_PBE - dSx_PAW
    vxc_eff_ev = vxc_ev - dsx_paw
    vxc_eff_ha = vxc_eff_ev / HA_TO_EV

    if args.in_place:
        bak = os.path.join(os.path.dirname(vxc_in), "vxc_out_pbe.dat")
        if not os.path.exists(bak):
            shutil.copy2(vxc_in, bak)
            print(f"Backed up original PBE vxc to: {bak}")
        out_path = vxc_in
    elif args.out:
        out_path = args.out
    else:
        out_path = os.path.join(os.path.dirname(vxc_in), "vxc_out_paw.dat")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    write_vxc_out(out_path, vxc_eff_ha, vxc_eff_ev)
    print(f"\nWrote PAW-corrected vxc file: {out_path} ({nk} kpts x {nspin_vxc} spin x {nb} bands)")


if __name__ == "__main__":
    main()
