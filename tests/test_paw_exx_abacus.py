"""Unit tests for scripts/paw_exx_abacus.py."""
import importlib.util
from pathlib import Path
import numpy as np
import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "paw_exx_abacus.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("paw_exx_abacus", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


paw = _load_module()


def test_neutral_atom_shell_partition():
    # Cu (Z=29, z_val=19): core 1s2 2s2 2p6 (10), val 3s2 3p6 3d10 4s1 (19)
    shells, val = paw.get_neutral_atom_shells(29, 19.0)
    core_e = sum(o for _, _, o, c in shells if c)
    val_e = sum(o for _, _, o, _ in val)
    assert core_e == pytest.approx(10.0)
    assert val_e == pytest.approx(19.0)
    assert [(n, l) for n, l, _, _ in val] == [(3, 0), (3, 1), (3, 2), (4, 0)]

    # Ga (Z=31, z_val=13): core 18, val 3d10 4s2 4p1
    shells_ga, val_ga = paw.get_neutral_atom_shells(31, 13.0)
    assert sum(o for _, _, o, c in shells_ga if c) == pytest.approx(18.0)
    assert sum(o for _, _, o, _ in val_ga) == pytest.approx(13.0)

    # Si (Z=14, z_val=4): core 10, val 3s2 3p2
    shells_si, val_si = paw.get_neutral_atom_shells(14, 4.0)
    assert sum(o for _, _, o, c in shells_si if c) == pytest.approx(10.0)
    assert sum(o for _, _, o, _ in val_si) == pytest.approx(4.0)


def test_wigner3j_zero_sq_identities():
    assert paw.wigner3j_zero_sq(0, 0, 0) == pytest.approx(1.0)
    assert paw.wigner3j_zero_sq(1, 0, 1) == pytest.approx(1.0 / 3.0)
    assert paw.wigner3j_zero_sq(1, 2, 1) == pytest.approx(2.0 / 15.0)
    assert paw.wigner3j_zero_sq(1, 1, 1) == pytest.approx(0.0)
    assert paw.wigner3j_zero_sq(2, 0, 2) == pytest.approx(1.0 / 5.0)


def test_select_channel_dsx():
    # Semicore-only channel (e.g. Cu 3p at -72 eV): applies to semicore, 0 for conduction/valence
    ch_sc = [{"e_ae_ev": -72.0, "dsx_paw": -0.4334}]
    assert paw.select_channel_dsx(ch_sc, -65.0, 0.0) == pytest.approx(-0.4334)
    assert paw.select_channel_dsx(ch_sc, 2.0, 0.0) == pytest.approx(0.0)

    # Dual s channel (3s semicore + 4s valence)
    ch_dual = [
        {"e_ae_ev": -114.7, "dsx_paw": 0.1261},
        {"e_ae_ev": -4.6, "dsx_paw": 0.1368},
    ]
    assert paw.select_channel_dsx(ch_dual, -100.0, 0.0) == pytest.approx(0.1261)
    assert paw.select_channel_dsx(ch_dual, 1.0, 0.0) == pytest.approx(0.1368)


def test_csr_complex_and_real_tokens(tmp_path):
    csr_text = """STEP: 0
2 number of localized basis
1 number of Bravais lattice vector R
0 0 0 3
# CSR values
(1.5,0.25) 0.5 (2.0,-0.25)
# CSR column indices
0 1 1
# CSR row pointers
0 2 3
"""
    p = tmp_path / "hrs1_nao.csr"
    p.write_text(csr_text)
    dim, blocks = paw.parse_abacus_csr_R(str(p), is_complex=True)
    assert dim == 2
    assert len(blocks) == 1
    R, M = blocks[0]
    assert R == (0, 0, 0)
    assert M[0, 0] == pytest.approx(1.5 + 0.25j)
    assert M[0, 1] == pytest.approx(0.5 + 0.0j)
    assert M[1, 1] == pytest.approx(2.0 - 0.25j)


def test_vxc_out_roundtrip(tmp_path):
    vxc_ev = np.array([[[ -10.5, -5.2, 1.3 ]], [[ -9.8, -4.9, 1.7 ]]])
    vxc_ha = vxc_ev / paw.HA_TO_EV
    p = tmp_path / "vxc_out_paw.dat"
    paw.write_vxc_out(str(p), vxc_ha, vxc_ev)
    nk, nsp, nb, ha2, ev2 = paw.parse_vxc_out(str(p))
    assert (nk, nsp, nb) == (2, 1, 3)
    assert np.allclose(ev2, vxc_ev, atol=1e-12)
    assert np.allclose(ha2, vxc_ha, atol=1e-12)


def test_soc_spinor_lowdin_weights():
    # Verify 2N x 2N spinor Lowdin projection matches nspin=1 in zero-SOC limit
    H0 = np.array([[-1.0, 0.2, 0.0], [0.2, -0.3, 0.1], [0.0, 0.1, 0.8]])
    S0 = np.array([[1.0, 0.15, 0.02], [0.15, 1.0, 0.1], [0.02, 0.1, 1.0]])

    s_ev, s_U = np.linalg.eigh(S0)
    S_m12 = (s_U / np.sqrt(s_ev)[None, :]) @ s_U.T
    _, C1 = np.linalg.eigh(S_m12 @ H0 @ S_m12)
    W1 = np.abs(C1) ** 2

    N = H0.shape[0]
    H4 = np.zeros((2 * N, 2 * N), dtype=np.complex128)
    S4 = np.zeros((2 * N, 2 * N), dtype=np.complex128)
    H4[0::2, 0::2] = H0
    H4[1::2, 1::2] = H0
    S4[0::2, 0::2] = S0
    S4[1::2, 1::2] = S0
    s4_ev, s4_U = np.linalg.eigh(S4)
    S4_m12 = (s4_U / np.sqrt(s4_ev)[None, :]) @ s4_U.conj().T
    _, C4 = np.linalg.eigh(S4_m12 @ H4 @ S4_m12)
    W4 = np.abs(C4) ** 2

    # Sum up/down spinor components for each spatial orbital
    W4_spatial = W4[0::2, :] + W4[1::2, :]
    assert np.allclose(W4_spatial.sum(axis=0), 1.0, atol=1e-12)
    for ib in range(N):
        assert np.allclose(W4_spatial[:, 2 * ib], W1[:, ib], atol=1e-12)
        assert np.allclose(W4_spatial[:, 2 * ib + 1], W1[:, ib], atol=1e-12)
