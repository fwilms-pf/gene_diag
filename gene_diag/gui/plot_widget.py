"""Matplotlib canvas widget for NRG plots and info display.

Transpiled from the WIDGET_DRAW region of IDL gui.pro.
Provides an embedded matplotlib figure for plotting nrg time traces,
geometry coefficients, and textual parameter summaries.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QVBoxLayout, QWidget

if TYPE_CHECKING:
    from gene_diag.core.state import DiagState


class PlotWidget(QWidget):
    """Embedded matplotlib figure canvas for the diagnostics GUI.

    Mirrors the left-side WIDGET_DRAW (480x380) in the IDL GUI.
    Shows nrg time traces, geometry, parameter info, or a blank canvas.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.figure = Figure(figsize=(6, 4), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)

        self._cursor_lines: list = []
        self._redraw_fn: Callable[[], None] | None = None
        self.canvas.mpl_connect("resize_event", self._on_resize)
        self.clear()

    # ------------------------------------------------------------------
    # Sizing helpers
    # ------------------------------------------------------------------

    def _text_params(self, n_lines: int) -> tuple[float, float]:
        """Compute (font_size, dy) that fit *n_lines* in the figure.

        *dy* is returned in axes-fraction coordinates.  Font size is in
        points, clamped to [6, 22].  The layout fills the available
        figure area so text is comfortably large.
        """
        fig_w, fig_h = self.figure.get_size_inches()
        # Use 95% of figure height.  Line spacing = 2× font height
        # gives generous gaps between rows.
        # n_lines * fs * 2.0 / 72 <= 0.95 * fig_h
        fs = 0.95 * fig_h * 72 / (n_lines * 2.0)
        # Cap by width — the columnar layouts need at most ~40 chars
        # in any single span, so use 40 as the divisor.
        fs = min(fs, fig_w * 72 / 40)
        fs = min(fs, 22.0)
        fs = max(fs, 6.0)
        dy = (fs * 2.0 / 72) / fig_h  # axes fraction per line
        return fs, dy

    def _on_resize(self, event) -> None:
        """Redraw the current info display on canvas resize."""
        if self._redraw_fn is not None:
            self._redraw_fn()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """Clear the canvas and show a welcome message."""
        self._redraw_fn = None
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.text(
            0.5, 0.5,
            "GENE Diagnostics",
            ha="center", va="center",
            fontsize=16, color="gray",
            transform=ax.transAxes,
        )
        ax.set_axis_off()
        self.canvas.draw()

    def plot_nrg(self, state: DiagState, reuse_data: bool = False) -> None:
        """Read and plot nrg time traces.

        Mirrors IDL plot_nrg_data / the "nrg data" button action.
        Plots Q_es (column 6) for each species, with vertical cursor
        lines at start_t and end_t.

        If *reuse_data* is True, skip reading from disk and reuse
        the data already stored in state.nrg (for fast cursor updates).
        """
        from gene_diag.lib.nrg_lib import read_nrg, get_nrg_string

        if not reuse_data:
            read_nrg(state)

        if state.nrg is None:
            self._show_text("No nrg data found.")
            return

        # Store redraw so resize works (always reuse cached data)
        self._redraw_fn = lambda: self.plot_nrg(state, reuse_data=True)

        times = state.nrg["time"]
        data = state.nrg["data"]
        par = state.par
        nrgcols = par.nrgcols
        n_spec = par.n_spec if par.n_spec > 0 else 1

        self.figure.clear()

        # Plot Q_es (column 6) and Gamma_es (column 4) for each species
        cols_to_plot = [6, 4]  # Q_es, Gamma_es
        n_plots = min(len(cols_to_plot), 2)

        for plot_idx, col in enumerate(cols_to_plot):
            ax = self.figure.add_subplot(n_plots, 1, plot_idx + 1)
            for sp in range(n_spec):
                data_col = sp * nrgcols + col
                if data_col < data.shape[1]:
                    sp_name = (
                        state.species[sp].name
                        if sp < len(state.species) else f"sp{sp}"
                    )
                    ax.plot(times, data[:, data_col], label=sp_name)
            label = get_nrg_string(state, col, fancy=True)
            ax.set_ylabel(label)
            if plot_idx == n_plots - 1:
                ax.set_xlabel(r"$t \; [a/c_s]$")
            ax.legend(fontsize="small", loc="upper right")

            # Lock x-axis to data range; cursor lines are clipped automatically
            ax.set_xlim(times[0], times[-1])
            for t_val in [state.start_t, state.end_t]:
                ax.axvline(t_val, color="red", linestyle="--", alpha=0.6)

        self.figure.tight_layout()
        self.canvas.draw()

    def show_series_info(self, state: DiagState) -> None:
        """Display series info grouped by GENE parameter-file namelist blocks.

        Sections: &species, &box, &geometry, &general.
        Font sizes scale with the figure dimensions.  Labels are bold
        (with LaTeX formatting where appropriate), values are regular weight.
        """
        self._redraw_fn = lambda: self.show_series_info(state)

        par = state.par
        species = state.species

        def _v(val: float, prec: int = 3) -> str:
            return f"{val:.{prec}g}"

        # --- Build sections: list of (header, [(label, value), ...]) ---
        # label: bold text (may contain mathtext), value: regular monospace.
        sections: list[tuple[str, list[tuple[str, str]]]] = []

        # &box
        ly_val = 2 * np.pi / par.kymin if par.kymin > 0 else 0.0
        box: list[tuple[str, str]] = [
            (r"$\mathbf{n_{kx}, n_{ky}, n_z}$", f"{par.nkx0}, {par.nky0}, {par.nz0}"),
            (r"$\mathbf{n_v, n_w}$",             f"{par.nv0}, {par.nw0}"),
            (r"$\mathbf{L_x, L_y}$",             f"{_v(par.lx,4)}, {_v(ly_val,4)}"),
            (r"$\mathbf{k_{y,min}}$",             _v(par.kymin, 4)),
            (r"$\mathbf{L_v, L_w}$",             f"{_v(par.lv,4)}, {_v(par.lw,4)}"),
        ]
        if par.x0 != 0.5 or not par.x_local:
            box.append((r"$\mathbf{x_0}$", _v(par.x0, 4)))
        sections.append(("box", box))

        # &geometry
        geom: list[tuple[str, str]] = [
            ("Geometry",                          par.magn_geometry or "unknown"),
            (r"$\mathbf{q_0}$",                   _v(par.q0)),
            (r"$\mathbf{\hat{s}}$",               _v(par.shat)),
        ]
        if par.rhostar != 0:
            geom.append((r"$\mathbf{1/\rho^*}$", _v(1.0 / par.rhostar, 4)))
        if par.amhd != 0:
            geom.append((r"$\boldsymbol{\alpha}_\mathbf{MHD}$", _v(par.amhd, 4)))
        sections.append(("geometry", geom))

        # &general
        sim_type = "nonlinear" if par.nonlinear else "linear"
        if not par.x_local:
            sim_type += ", global"
        gen: list[tuple[str, str]] = [
            ("Type",                                          sim_type),
            (r"$\boldsymbol{\beta}$",                         _v(par.beta, 4)),
            (r"$\boldsymbol{\nu}_\mathbf{coll}$",             _v(par.coll, 4)),
            (r"$\boldsymbol{\gamma}_\mathbf{E\times B}$",     _v(par.ExBrate, 4)),
        ]
        if par.hyp_x != 0 or par.hyp_z != 0:
            gen.append((r"$\mathbf{hyp_{x,y,z,v}}$",
                        f"{_v(par.hyp_x)}, {_v(par.hyp_y)}, "
                        f"{_v(par.hyp_z)}, {_v(par.hyp_v)}"))
        sections.append(("general", gen))

        # --- Count lines for sizing ---
        n_sp = len(species) if species else 0
        total_lines = 1 + (1 + n_sp) if species else 1
        for _, items in sections:
            total_lines += 1  # section header
            total_lines += (len(items) + 1) // 2  # two-column rows

        fs, dy = self._text_params(total_lines)

        # --- Draw ---
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_axis_off()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        run_str = state.series.run_labels or ""
        ax.text(0.5, 1.0 - dy * 0.2, f"Series Info  (runs: {run_str})",
                fontsize=fs * 1.15, fontweight="bold", ha="center",
                va="top", transform=ax.transAxes)

        y = 1.0 - dy * 1.3

        # --- &species table ---
        if species:
            ax.text(0.03, y, "&species", fontsize=fs, fontweight="bold",
                    color="0.35", transform=ax.transAxes, va="top")
            y -= dy

            # Build header + rows as formatted monospace lines
            hdr = (f"{'name':<10s} {'omn':>7s} {'omt':>7s} "
                   f"{'mass':>9s} {'charge':>6s} {'temp':>5s} {'dens':>5s}")
            ax.text(0.04, y, hdr, fontsize=fs * 0.85, family="monospace",
                    fontweight="bold", transform=ax.transAxes, va="top")
            y -= dy

            for sp in species:
                row = (f"{sp.name:<10s} {_v(sp.omn):>7s} {_v(sp.omt):>7s} "
                       f"{sp.mass:>9.2e} {_v(sp.charge):>6s} "
                       f"{_v(sp.temp):>5s} {_v(sp.dens):>5s}")
                ax.text(0.04, y, row, fontsize=fs * 0.85, family="monospace",
                        transform=ax.transAxes, va="top")
                y -= dy

        # --- Parameter sections ---
        # Two columns.  Each entry = two text elements at fixed x-positions:
        #   label (bold) at col_label_x, value (regular) at col_value_x.
        # Fixed positions prevent overlap regardless of mathtext width.
        COL1_LABEL = 0.04
        COL1_VALUE = 0.22
        COL2_LABEL = 0.52
        COL2_VALUE = 0.70

        for sec_name, items in sections:
            ax.text(0.03, y, f"&{sec_name}", fontsize=fs, fontweight="bold",
                    color="0.35", transform=ax.transAxes, va="top")
            y -= dy

            mid = (len(items) + 1) // 2
            for i, (label, value) in enumerate(items):
                if i < mid:
                    lx, vx = COL1_LABEL, COL1_VALUE
                    row = i
                else:
                    lx, vx = COL2_LABEL, COL2_VALUE
                    row = i - mid
                row_y = y - row * dy
                ax.text(lx, row_y, label, fontsize=fs,
                        fontweight="bold", transform=ax.transAxes, va="top")
                ax.text(vx, row_y, value, fontsize=fs,
                        family="monospace", transform=ax.transAxes, va="top")

            y -= mid * dy

        self.canvas.draw()

    def show_ref_values(self, state: DiagState) -> None:
        """Display reference values in a formatted table.

        Mirrors IDL refvalues_info: shows 8 reference values including
        the two derived quantities (thermal velocity and gyroradius).
        Font sizes scale with the figure dimensions.
        """
        import math

        self._redraw_fn = lambda: self.show_ref_values(state)

        par = state.par

        v_ref = math.sqrt(par.Tref * par.Qref / par.mref)
        rho_ref = math.sqrt(par.mref * par.Tref / par.Qref) / par.Bref
        rho_star = rho_ref / par.Lref if par.Lref > 0 else 0.0
        T_ref_J = par.Tref * par.Qref  # eV -> Joules
        Q_gB = par.nref * T_ref_J * v_ref * rho_star**2
        Gamma_gB = par.nref * v_ref * rho_star**2

        entries = [
            (r"$L_\mathrm{ref}$",          f"{par.Lref:.6g} m"),
            (r"$B_\mathrm{ref}$",          f"{par.Bref:.6g} T"),
            (r"$q_\mathrm{ref}$",          f"{par.Qref:.6g} C"),
            (r"$m_\mathrm{ref}$",          f"{par.mref:.6g} kg"),
            (r"$T_\mathrm{ref}$",          f"{par.Tref:.6g} eV"),
            (r"$n_\mathrm{ref}$",          f"{par.nref:.6g} m$^{{-3}}$"),
            (r"$v_\mathrm{ref}$",          f"{v_ref:.6g} m/s"),
            (r"$\rho_\mathrm{ref}$",       f"{rho_ref:.6g} m"),
            (r"$Q_\mathrm{gB}$",           f"{Q_gB:.6g} W/m$^2$"),
            (r"$\Gamma_\mathrm{gB}$",      f"{Gamma_gB:.6g} 1/(m$^2$s)"),
        ]

        # title + 8 entries
        total_lines = 1 + len(entries) + 1
        fs, dy = self._text_params(total_lines)

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_axis_off()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        ax.text(0.5, 1.0 - dy * 0.3, "Reference Values",
                fontsize=fs * 1.3, fontweight="bold", ha="center",
                va="top", transform=ax.transAxes)

        y_start = 1.0 - dy * 1.8
        for i, (label, value) in enumerate(entries):
            y = y_start - i * dy
            ax.text(0.08, y, label, fontsize=fs, va="center",
                    transform=ax.transAxes)
            ax.text(0.32, y, "=", fontsize=fs, va="center",
                    family="monospace", transform=ax.transAxes)
            ax.text(0.37, y, value, fontsize=fs, va="center",
                    family="monospace", transform=ax.transAxes)

        self.canvas.draw()

    def show_geometry(self, state: DiagState) -> None:
        """Plot geometry coefficients along z."""
        self._redraw_fn = lambda: self.show_geometry(state)

        geom = state.series.geom
        if geom is None:
            self._show_text("No geometry data loaded.")
            return

        par = state.par
        z = par.z if par.z is not None else np.linspace(
            -np.pi * par.n_pol, np.pi * par.n_pol, par.nz0,
        )

        self.figure.clear()

        quantities = []
        if geom.Bfield is not None:
            bdata = geom.Bfield
            if bdata.ndim > 1:
                bdata = bdata[bdata.shape[0] // 2, :]
            quantities.append(("B(z)", bdata))
        if geom.gxx is not None:
            gdata = geom.gxx
            if gdata.ndim > 1:
                gdata = gdata[gdata.shape[0] // 2, :]
            quantities.append((r"$g^{xx}$(z)", gdata))
        if geom.jacobian is not None:
            jdata = geom.jacobian
            if jdata.ndim > 1:
                jdata = jdata[jdata.shape[0] // 2, :]
            quantities.append(("J(z)", jdata))

        n = len(quantities)
        if n == 0:
            self._show_text("Geometry loaded but no plottable data.")
            return

        for i, (label, ydata) in enumerate(quantities):
            ax = self.figure.add_subplot(n, 1, i + 1)
            z_plot = z[:len(ydata)] if len(z) >= len(ydata) else np.arange(len(ydata))
            ax.plot(z_plot, ydata)
            ax.set_ylabel(label)
            if i == n - 1:
                ax.set_xlabel(r"$z / q_0 R$")

        self.figure.tight_layout()
        self.canvas.draw()

    def _show_text(self, text: str, title: str = "") -> None:
        """Display multiline text centered on the canvas."""
        self._redraw_fn = None
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_axis_off()

        n_lines = max(text.count("\n") + 1, 3)
        fs, _ = self._text_params(n_lines + 2)

        if title:
            ax.text(0.5, 0.98, title, fontsize=fs * 1.2, fontweight="bold",
                    ha="center", va="top", transform=ax.transAxes)

        ax.text(
            0.05, 0.88,
            text,
            ha="left", va="top",
            fontsize=fs, family="monospace",
            transform=ax.transAxes,
        )
        self.canvas.draw()
