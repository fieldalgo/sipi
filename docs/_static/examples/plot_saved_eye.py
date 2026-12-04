# Copyright 2026 Yongha Kim (FieldAlgo)
# SPDX-License-Identifier: Apache-2.0
"""Plot tutorial 16's actual NRZ eye receipt; no SIPI calculation is repeated.

Usage: python plot_saved_eye.py receipt.json --output saved-eye.png
Requires NumPy and Matplotlib. The input is the receipt written by sipi run.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--output", type=Path, default=Path("saved-eye.png"))
    args = parser.parse_args()
    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    execution = receipt["execution"]
    if execution["status"] != "complete":
        raise SystemExit("The receipt does not contain a completed calculation.")
    result = execution["result"]
    if result["model"] != "nrz-terminated-pulse":
        raise SystemExit("This plotting example expects an NRZ eye receipt.")
    bit = result["bit_eye"]
    stat = result["statistical_eye"]
    phase = np.asarray(bit["phase_ui"])
    half_step = (phase[1] - phase[0]) / 2
    phase_edges = np.r_[phase[0] - half_step, phase + half_step]
    counts = np.asarray(bit["histogram"])
    ber = np.asarray(stat["ber"])

    with plt.rc_context({"font.size": 10, "axes.titleweight": "bold"}):
        fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.5), layout="constrained")
        fig.suptitle("Saved eye calculation | 25 Gb/s NRZ | CTLE + 1-tap ideal DFE",
                     fontsize=13, fontweight="bold")
        density = axes[0].pcolormesh(
            phase_edges, bit["voltage_edges_v"],
            np.ma.masked_equal(counts.T, 0),
            cmap="magma", norm=LogNorm(vmin=1, vmax=max(2, counts.max())),
            shading="flat", rasterized=True)
        axes[0].set_title(f"PRBS9 bit eye: {bit['height_v']:.3f} V, "
                          f"{bit['width_ui']:.3f} UI")
        fig.colorbar(density, ax=axes[0], label="Pattern samples per bin")
        # This is a display floor only; the receipt's BER values are unchanged.
        probability = axes[1].pcolormesh(
            stat["phase_ui"], stat["voltage_v"], np.maximum(ber.T, 1e-15),
            cmap="viridis", norm=LogNorm(vmin=1e-15, vmax=0.5),
            shading="nearest", rasterized=True)
        axes[1].contour(stat["phase_ui"], stat["voltage_v"], ber.T,
                        levels=[stat["target_ber"]], colors="white", linewidths=1.4)
        axes[1].set_title(f"Statistical eye: {stat['height_v']:.3f} V, "
                          f"{stat['width_ui']:.3f} UI")
        colorbar = fig.colorbar(probability, ax=axes[1], label="BER (display floor 1e-15)")
        colorbar.set_ticks([1e-15, 1e-12, 1e-9, 1e-6, 1e-3])
        colorbar.set_ticklabels(["1e-15", "1e-12", "1e-9", "1e-6", "1e-3"])
        for axis in axes:
            axis.set(xlabel="Phase from main cursor [UI]",
                     ylabel="Receiver differential voltage [V]",
                     xlim=(phase_edges[0], phase_edges[-1]), ylim=(-0.4, 0.4))
            axis.set_xticks([-1, -0.5, 0, 0.5, 1])
            axis.axhline(0, color="#888888", linewidth=0.5, alpha=0.5)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.output, dpi=180, metadata={"Description":
            "Actual SIPI tutorial 16 receipt; synthetic extracted channel. "
            "White contour: target BER. DC is extrapolated; retain receipt diagnostics."})
        plt.close(fig)
    print(f"Wrote {args.output.name}; plotted the receipt without rerunning SIPI.")
    for message in result["diagnostics"]["warnings"]:
        print("Warning:", message)
    for message in result["diagnostics"]["notes"]:
        print("Note:", message)


if __name__ == "__main__":
    main()
