import inspect
from pathlib import Path

import gplugins.tidy3d as gt
import matplotlib.pyplot as plt
import numpy as np
import tidy3d as td

SAVE_PLOTS = True
OUT_DIR = Path("outputs_lab1")
OUT_DIR.mkdir(exist_ok=True)


def save_or_show(fig, filename: str) -> None:
    fig.tight_layout()
    if SAVE_PLOTS:
        out_path = OUT_DIR / filename
        fig.savefig(out_path, dpi=200, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved: {out_path}")
    else:
        plt.show()


def plot_field_safe(waveguide, mode_index: int, field_name: str, title: str, filename: str) -> None:
    sig = inspect.signature(waveguide.plot_field)
    kwargs = {
        "mode_index": mode_index,
        "field_name": field_name,
        "value": "real",
        "cmap": "coolwarm",
        "xlim": (-1.5, 1.5),
        "ylim": (-0.7, 1.0),
    }

    if "ax" in sig.parameters:
        fig, ax = plt.subplots(figsize=(6, 4))
        waveguide.plot_field(**kwargs, ax=ax)
        ax.set_title(title)
    else:
        plt.figure(figsize=(6, 4))
        waveguide.plot_field(**kwargs)
        plt.title(title)
        fig = plt.gcf()

    save_or_show(fig, filename)


def plot_index_safe(waveguide, title: str, filename: str) -> None:
    sig = inspect.signature(waveguide.plot_index)
    if "ax" in sig.parameters:
        fig, ax = plt.subplots(figsize=(6, 4))
        waveguide.plot_index(ax=ax)
        ax.set_title(title)
    else:
        plt.figure(figsize=(6, 4))
        waveguide.plot_index()
        plt.title(title)
        fig = plt.gcf()

    save_or_show(fig, filename)


nm = 1e-3
wavelength = np.linspace(1500, 1600, 11) * nm
f = td.C_0 / wavelength

# 1.1.1. Crystalline Silicon
si_complex = td.material_library["cSi"]["Li1993_293K"].eps_model(f)
si_index, _ = td.Medium.eps_complex_to_nk(si_complex)
fig, ax = plt.subplots()
ax.scatter(wavelength, si_index, edgecolors="k", facecolors="none")
ax.plot(wavelength, si_index)
ax.set_title("Silicon refractive index")
ax.set_xlabel("Wavelength (um)")
ax.set_ylabel("n")
ax.grid()
save_or_show(fig, "1_1_1_si_index.png")

# 1.1.2. Silicon Nitride
nitride_complex = td.material_library["Si3N4"]["Luke2015PMLStable"].eps_model(f)
nitride_index, _ = td.Medium.eps_complex_to_nk(nitride_complex)
fig, ax = plt.subplots()
ax.scatter(wavelength, nitride_index, edgecolors="k", facecolors="none")
ax.plot(wavelength, nitride_index)
ax.set_title("Silicon nitride refractive index")
ax.set_xlabel("Wavelength (um)")
ax.set_ylabel("n")
ax.grid()
save_or_show(fig, "1_1_2_sin_index.png")

# 1.1.3. Silicon Dioxide
box_complex = td.material_library["SiO2"]["Horiba"].eps_model(f)
box_index, _ = td.Medium.eps_complex_to_nk(box_complex)
fig, ax = plt.subplots()
ax.scatter(wavelength, box_index, edgecolors="k", facecolors="none")
ax.plot(wavelength, box_index)
ax.set_title("SiO2 refractive index")
ax.set_xlabel("Wavelength (um)")
ax.set_ylabel("n")
ax.grid()
save_or_show(fig, "1_1_3_sio2_index.png")

# 1.2. Cross-Section Definition
deep_waveguide = gt.modes.Waveguide(
    core_width=1.2,
    core_thickness=300 * nm,
    slab_thickness=0 * nm,
    core_material="sin",
    clad_material="sio2",
    wavelength=1550 * nm,
    num_modes=4,
    max_grid_scaling=1.5,
    grid_resolution=20,
    cache_path=".cache/",
    precision="double",
)
plot_index_safe(deep_waveguide, "Waveguide index profile", "1_2_waveguide_index.png")

# 1.3.1. Numerical results
print("n_eff:", deep_waveguide.n_eff)
print("fraction_te:", deep_waveguide.fraction_te)
print("fraction_tm:", deep_waveguide.fraction_tm)

# 1.3.4. Mode field plots
field_specs = [
    (0, "Ex", "Mode 0 - Ex (real)", "1_3_mode0_ex.png"),
    (1, "Ey", "Mode 1 - Ey (real)", "1_3_mode1_ey.png"),
    (2, "Ex", "Mode 2 - Ex (real)", "1_3_mode2_ex.png"),
    (3, "Ey", "Mode 3 - Ey (real)", "1_3_mode3_ey.png"),
]
for mode_idx, field_name, title, fname in field_specs:
    plot_field_safe(deep_waveguide, mode_idx, field_name, title, fname)

# LO.2. Width dependence
wg_sweep = gt.modes.Waveguide(
    wavelength=1.55,
    core_width=1.2,
    core_material="sin",
    clad_material="sio2",
    core_thickness=300 * nm,
    slab_thickness=0 * nm,
    num_modes=4,
    cache_path=".cache/",
    precision="double",
    max_grid_scaling=1.2,
    grid_resolution=20,
)

w = np.linspace(0.8, 1.5, 21)
sweep_neff = gt.modes.sweep_n_eff(wg_sweep, core_width=w)
sweep_tefraction = gt.modes.sweep_fraction_te(wg_sweep, core_width=w)

fig, ax = plt.subplots(figsize=(10, 5))
scatter_handle = None
for k in range(sweep_neff.shape[1]):
    scatter_handle = ax.scatter(
        w,
        sweep_neff[:, k].real,
        edgecolors="k",
        c=sweep_tefraction.sel(mode_index=k),
        vmin=0,
        vmax=1,
        label="__nolegend__",
        cmap="bwr",
    )
    ax.plot(w, sweep_neff[:, k].real, label=f"Mode {k}")

ax.set_title("Deep waveguide width sweep - 1550nm")
ax.set_xlabel("Width (um)")
ax.set_ylabel("neff")
ax.grid()
ax.hlines(
    np.mean(box_index),
    xmin=np.min(w),
    xmax=np.max(w),
    colors="k",
    linestyles="dashed",
    label="SiO2 index",
)
ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
if scatter_handle is not None:
    fig.colorbar(scatter_handle, ax=ax, orientation="horizontal", fraction=0.04).set_label(
        "TE fraction"
    )
fig.subplots_adjust(right=0.82)
save_or_show(fig, "lo2_width_sweep.png")

# LO.3. Wavelength behavior
wl_vec = np.linspace(1.5, 1.6, 11)
f_vec = td.C_0 / wl_vec
box_complex_wl = td.material_library["SiO2"]["Horiba"].eps_model(f_vec)
box_index_wl, _ = td.Medium.eps_complex_to_nk(box_complex_wl)

wg_wl = gt.modes.Waveguide(
    wavelength=wl_vec,
    core_width=1.2,
    core_thickness=300 * nm,
    slab_thickness=0.0,
    core_material="sin",
    clad_material="sio2",
    num_modes=4,
    cache_path=".cache/",
    precision="double",
    max_grid_scaling=1.2,
    grid_resolution=20,
)

res_neff = wg_wl.n_eff
fig, ax = plt.subplots(figsize=(10, 5))
for k in range(res_neff.shape[1]):
    ax.scatter(wl_vec, res_neff[:, k].real, edgecolors="k", facecolors="none", label="__nolegend__")
    ax.plot(wl_vec, res_neff[:, k].real, label=f"Mode {k}")

ax.set_title("Deep waveguide width=1.2")
ax.set_xlabel("Wavelength (um)")
ax.set_ylabel("neff")
ax.grid()
ax.plot(wl_vec, box_index_wl, "k--", label="SiO2 index")
ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
fig.subplots_adjust(right=0.82)
save_or_show(fig, "lo3_wavelength_sweep.png")