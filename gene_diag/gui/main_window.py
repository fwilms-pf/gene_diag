"""Main application window for the GENE diagnostics GUI.

Transpiled from IDL gui.pro: load_gui_elements, gui_main_event,
load_form, save_form, apply_form.

Layout:
  QMainWindow
    QSplitter(Vertical)
      top: QSplitter(Horizontal)
        left: PlotWidget
        right: QVBoxLayout(PathControls, RunControls, OutputControls)
      bottom: TabManager
    StatusBar
"""

from __future__ import annotations

import io
import json
import sys
import traceback
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from gene_diag.core.state import DiagState, FileParInfo
from gene_diag.gui.output_controls import OutputControls
from gene_diag.gui.path_controls import PathControls
from gene_diag.gui.plot_widget import PlotWidget
from gene_diag.gui.run_controls import RunControls
from gene_diag.gui.tab_manager import TabManager
from gene_diag.io.file_path import get_file_path
from gene_diag.plugins.registry import PluginRegistry


# ---------------------------------------------------------------------------
# Worker thread for running diagnostics
# ---------------------------------------------------------------------------

class DiagWorker(QThread):
    """Background worker that executes the diagnostic data loop.

    Runs data_loop() in a separate thread so the GUI stays responsive.
    Captures stdout to emit progress messages.
    """

    progress = pyqtSignal(str)
    step_progress = pyqtSignal(int, int)
    finished_ok = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(
        self,
        state: DiagState,
        plugins: list,
        tab_name: str,
    ) -> None:
        super().__init__()
        self.state = state
        self.plugins = plugins
        self.tab_name = tab_name

    def run(self) -> None:
        from gene_diag.lib.data_loop import data_loop

        # Wire progress callback to emit step_progress signal
        def _progress_cb(step: int, total: int, msg: str) -> None:
            self.step_progress.emit(step, total)
            if msg:
                self.progress.emit(msg)

        self.state.progress_callback = _progress_cb

        # Capture print output and relay as progress signals
        buf = _SignalWriter(self.progress)
        try:
            with redirect_stdout(buf):
                data_loop(
                    self.state, self.plugins,
                    tab_name=self.tab_name, quiet=False,
                )
            self.finished_ok.emit()
        except Exception:
            self.error.emit(traceback.format_exc())


class _SignalWriter:
    """File-like object that emits a signal per line written."""

    def __init__(self, signal: pyqtSignal) -> None:
        self._signal = signal
        self._buffer = ""

    def write(self, text: str) -> int:
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            if line.strip():
                self._signal.emit(line.strip())
        return len(text)

    def flush(self) -> None:
        if self._buffer.strip():
            self._signal.emit(self._buffer.strip())
        self._buffer = ""


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

FORMS_DIR = Path(__file__).parent / "guiforms"
LAST_FORM = FORMS_DIR / "last_form.json"


class MainWindow(QMainWindow):
    """Main application window.

    Mirrors the IDL gui.window.main widget hierarchy.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("GENE Diagnostics")
        self.resize(1100, 800)

        # State and registry
        self._state = DiagState()
        self._registry = PluginRegistry()
        self._registry.discover()
        self._worker: DiagWorker | None = None

        # Build UI
        self._build_ui()

        # Connect signals
        self._connect_signals()

        # Load last form if available
        if LAST_FORM.exists():
            try:
                self._load_form_from_path(LAST_FORM)
            except Exception:
                pass

    def _build_ui(self) -> None:
        """Construct the widget hierarchy."""
        central = QWidget()
        self.setCentralWidget(central)

        main_splitter = QSplitter(Qt.Orientation.Vertical, central)
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(4, 4, 4, 4)
        outer_layout.addWidget(main_splitter)

        # --- Top half: plot + controls ---
        top_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: plot
        self._plot = PlotWidget()
        top_splitter.addWidget(self._plot)

        # Right: controls
        controls = QWidget()
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)

        self._path_ctrl = PathControls()
        controls_layout.addWidget(self._path_ctrl)

        self._run_ctrl = RunControls()
        controls_layout.addWidget(self._run_ctrl)

        self._out_ctrl = OutputControls()
        controls_layout.addWidget(self._out_ctrl)

        controls_layout.addStretch()
        top_splitter.addWidget(controls)

        top_splitter.setSizes([500, 500])
        main_splitter.addWidget(top_splitter)

        # --- Bottom half: tabs ---
        self._tab_mgr = TabManager(self._registry)
        main_splitter.addWidget(self._tab_mgr)

        main_splitter.setSizes([400, 400])

        # Status bar
        self.statusBar().showMessage("Ready")

    def _connect_signals(self) -> None:
        """Wire up signals from child widgets."""
        # Path controls
        self._path_ctrl.data_path_changed.connect(self._on_data_path_changed)

        # Run controls
        self._run_ctrl.btn_first.clicked.connect(self._set_first_time)
        self._run_ctrl.btn_last.clicked.connect(self._set_last_time)
        self._run_ctrl.time_range_changed.connect(self._on_time_range_changed)

        # Output controls
        self._out_ctrl.start_clicked.connect(self._start_diagnostics)
        self._out_ctrl.abort_clicked.connect(self._abort_diagnostics)
        self._out_ctrl.load_clicked.connect(self._load_form)
        self._out_ctrl.save_clicked.connect(self._save_form)
        self._out_ctrl.save_as_clicked.connect(self._save_form_as)
        self._out_ctrl.clear_clicked.connect(self._clear_form)
        self._out_ctrl.exit_clicked.connect(self.close)

        # Info buttons
        self._out_ctrl.nrg_data_clicked.connect(self._show_nrg)
        self._out_ctrl.series_info_clicked.connect(self._show_series_info)
        self._out_ctrl.ref_values_clicked.connect(self._show_ref_values)
        self._out_ctrl.geometry_clicked.connect(self._show_geometry)

        # PS file buttons
        self._out_ctrl.recent_ps_clicked.connect(self._open_recent_ps)
        self._out_ctrl.ps_files_clicked.connect(self._browse_ps_files)

    # --- Path handling ---

    def _on_data_path_changed(self, path: str) -> None:
        """Handle data path change: read parameters, update species, plot nrg."""
        self._state.data_path = path
        if not path:
            return

        # Resolve paths
        data_path = str(Path(path).resolve())
        if not data_path.endswith("/"):
            data_path += "/"
        self._state.data_path = data_path

        # Set default output path
        if not self._path_ctrl.out_path:
            self._state.out_path = data_path
        else:
            self._state.out_path = self._path_ctrl.out_path

        # Auto-detect runs
        from gene_diag.cli.runner import _detect_runs
        _detect_runs(self._state)
        if self._state.series.run_labels:
            self._path_ctrl.runs_edit.setText(self._state.series.run_labels)

        # Detect file format
        try:
            get_file_path("parameters", self._state, set_fmt=True)
        except Exception:
            self._state.file_par = FileParInfo()

        # Read parameters
        if self._state.file_par.exist:
            try:
                from gene_diag.core.parameters import read_par
                from gene_diag.core.normalization import set_reference_values

                read_par(self._state, self._state.file_par.path)
                set_reference_values(self._state)
                self._run_ctrl.update_species(self._state.species)
                self._run_ctrl.update_lref_options(self._state.species)
                self.statusBar().showMessage(
                    f"Loaded: {self._state.par.n_spec} species, "
                    f"grid {self._state.par.nkx0}x{self._state.par.nky0}x{self._state.par.nz0}"
                )
            except Exception as e:
                self.statusBar().showMessage(f"Parameter read error: {e}")
        else:
            self.statusBar().showMessage(f"No parameter file found in {path}")

    # --- Time buttons ---

    def _set_first_time(self) -> None:
        if not self._state.file_par.exist:
            return
        from gene_diag.lib.nrg_lib import get_nrg_time
        t = get_nrg_time(self._state, 0, first=True)
        self._run_ctrl.start_t_edit.setText(f"{t:.6g}")
        self._run_ctrl.time_range_changed.emit(
            self._run_ctrl.start_t, self._run_ctrl.end_t
        )

    def _set_last_time(self) -> None:
        if not self._state.file_par.exist:
            return
        from gene_diag.lib.nrg_lib import get_nrg_time
        n_runs = self._state.series.n_runs
        t = get_nrg_time(self._state, max(0, n_runs - 1), last=True)
        self._run_ctrl.end_t_edit.setText(f"{t:.6g}")
        self._run_ctrl.time_range_changed.emit(
            self._run_ctrl.start_t, self._run_ctrl.end_t
        )

    def _on_time_range_changed(self, start: float, end: float) -> None:
        """Update NRG plot dashed lines when time range is edited."""
        self._state.start_t = start
        self._state.end_t = end
        if self._state.nrg is not None:
            # Redraw NRG plot with cached data (no file re-read)
            self._plot.plot_nrg(self._state, reuse_data=True)
        elif self._state.file_par.exist:
            # First time: load and show NRG data
            self._show_nrg()

    # --- Info display ---

    def _show_nrg(self) -> None:
        self._apply_state()
        self._plot.plot_nrg(self._state)

    def _show_series_info(self) -> None:
        self._plot.show_series_info(self._state)

    def _show_ref_values(self) -> None:
        self._plot.show_ref_values(self._state)

    def _show_geometry(self) -> None:
        if self._state.series.geom is None and self._state.file_par.exist:
            try:
                from gene_diag.core.geometry import read_geometry
                read_geometry(self._state)
            except Exception as e:
                self.statusBar().showMessage(f"Geometry read error: {e}")
                return
        self._plot.show_geometry(self._state)

    # --- PS file handling ---

    def _open_recent_ps(self) -> None:
        """Open the most recently generated PS/EPS file(s)."""
        import subprocess
        import shutil

        recent_ps = self._state.series.recent_ps
        if not recent_ps:
            self.statusBar().showMessage("No recent PS files")
            return

        # Use configured viewer or find available one
        ps_viewer = self._state.cfg.ps_viewer if self._state.cfg else "gv"

        # Check if viewer exists
        if not shutil.which(ps_viewer):
            # Try common viewers
            for viewer in ["evince", "okular", "gv", "xdg-open"]:
                if shutil.which(viewer):
                    ps_viewer = viewer
                    break
            else:
                self.statusBar().showMessage(
                    f"No PS viewer found (tried: evince, okular, gv, xdg-open)"
                )
                return

        for ps_file in recent_ps:
            if Path(ps_file).exists():
                try:
                    subprocess.Popen([ps_viewer, ps_file])
                    self.statusBar().showMessage(f"Opened: {ps_file}")
                except Exception as e:
                    self.statusBar().showMessage(f"Failed to open {ps_file}: {e}")

    def _browse_ps_files(self) -> None:
        """Open a file dialog to browse for PS/EPS files."""
        from PyQt6.QtWidgets import QFileDialog
        import subprocess
        import shutil

        out_path = self._state.out_path or self._state.data_path or "."

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select PS/EPS Files",
            out_path,
            "PostScript Files (*.ps *.eps);;All Files (*)",
        )

        if not files:
            return

        # Use configured viewer or find available one
        ps_viewer = self._state.cfg.ps_viewer if self._state.cfg else "gv"

        if not shutil.which(ps_viewer):
            for viewer in ["evince", "okular", "gv", "xdg-open"]:
                if shutil.which(viewer):
                    ps_viewer = viewer
                    break
            else:
                self.statusBar().showMessage("No PS viewer found")
                return

        for ps_file in files:
            try:
                subprocess.Popen([ps_viewer, ps_file])
            except Exception as e:
                self.statusBar().showMessage(f"Failed to open {ps_file}: {e}")

    # --- Start diagnostics ---

    def _apply_state(self) -> None:
        """Read all GUI values into DiagState."""
        state = self._state

        # Paths
        data_path = self._path_ctrl.data_path
        if data_path:
            data_path = str(Path(data_path).resolve())
            if not data_path.endswith("/"):
                data_path += "/"
        state.data_path = data_path
        state.out_path = self._path_ctrl.out_path or data_path

        # Runs
        runs_text = self._path_ctrl.runs
        if runs_text:
            state.series.run_labels = runs_text
            state.series.n_runs = len(runs_text.split(","))

        # Time
        state.start_t = self._run_ctrl.start_t
        state.end_t = self._run_ctrl.end_t
        state.only_last = self._run_ctrl.only_last_cb.isChecked()
        state.sortmeth = self._run_ctrl.sortmeth
        state.sparsefac = self._run_ctrl.sparsefac

        # Species
        selected_species = self._run_ctrl.get_selected_species()
        if selected_species:
            state.spec_select = selected_species
            state.n_spec_sel = len(selected_species)
        else:
            state.spec_select = None
            state.n_spec_sel = 0

        # Output format
        state.out_format = self._out_ctrl.get_out_format()

        # File format detection
        if state.data_path:
            try:
                get_file_path("parameters", state, set_fmt=True)
            except Exception:
                pass

    def _abort_diagnostics(self) -> None:
        """Signal the running diagnostic loop to abort."""
        self._state.abort_requested.set()
        self.statusBar().showMessage("Aborting diagnostics...")

    def _start_diagnostics(self) -> None:
        """Run selected diagnostics in a background thread."""
        if self._worker is not None and self._worker.isRunning():
            self.statusBar().showMessage("Diagnostics already running")
            return

        self._state.abort_requested.clear()
        self._apply_state()

        # Clear recent output file lists before running
        self._state.series.recent_ps = []
        self._state.series.recent_h5 = []

        if not self._state.data_path:
            QMessageBox.warning(self, "Error", "No data path set.")
            return

        tab_name, plugins = self._tab_mgr.get_selected_plugins(self._state)

        if not plugins:
            QMessageBox.warning(
                self, "Error",
                "No diagnostics selected in the current tab.",
            )
            return

        # Auto-save form
        FORMS_DIR.mkdir(parents=True, exist_ok=True)
        self._save_form_to_path(LAST_FORM)

        self.statusBar().showMessage(
            f"Running {len(plugins)} diagnostic(s) on '{tab_name}'..."
        )
        self._out_ctrl.set_running(True)

        self._worker = DiagWorker(self._state, plugins, tab_name)
        self._worker.progress.connect(self._on_progress)
        self._worker.step_progress.connect(self._on_step_progress)
        self._worker.finished_ok.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, msg: str) -> None:
        self.statusBar().showMessage(msg)

    def _on_step_progress(self, current: int, total: int) -> None:
        self._out_ctrl.set_progress(current, total)

    def _on_finished(self) -> None:
        self._out_ctrl.set_running(False)

        aborted = self._state.abort_requested.is_set()

        # Update Recent PS button with any generated PS files
        if self._state.series.recent_ps:
            self._out_ctrl.set_recent_ps(self._state.series.recent_ps)

        if aborted:
            self.statusBar().showMessage("Diagnostics aborted by user.")
            return

        errors = self._state.plugin_errors
        if errors:
            summary = f"{len(errors)} plugin(s) had errors:\n\n"
            for name, stage, tb in errors:
                summary += f"  {name} ({stage}): {tb.splitlines()[-1]}\n"
            self.statusBar().showMessage(
                f"Completed with {len(errors)} error(s)"
            )
            QMessageBox.warning(self, "Plugin Errors", summary)
        else:
            self.statusBar().showMessage("Diagnostics completed.")

    def _on_error(self, tb: str) -> None:
        self._out_ctrl.set_running(False)
        self.statusBar().showMessage("Error during execution")
        QMessageBox.critical(self, "Diagnostic Error", tb)

    # --- Form save/load ---

    def _get_form_dict(self) -> dict[str, Any]:
        """Serialize entire GUI state to a dictionary."""
        return {
            "data_path": self._path_ctrl.data_path,
            "out_path": self._path_ctrl.out_path,
            "runs": self._path_ctrl.runs,
            "start_t": self._run_ctrl.start_t_edit.text(),
            "end_t": self._run_ctrl.end_t_edit.text(),
            "time_avg": self._run_ctrl.time_avg_cb.isChecked(),
            "only_last": self._run_ctrl.only_last_cb.isChecked(),
            "sortmeth": self._run_ctrl.sortmeth_edit.text(),
            "sparsefac": self._run_ctrl.sparsefac_edit.text(),
            "lref_index": self._run_ctrl.lref_combo.currentIndex(),
            "out_format": self._out_ctrl.get_out_format(),
            "tabs": self._tab_mgr.get_form_state(),
        }

    def _set_form_dict(self, form: dict[str, Any]) -> None:
        """Restore GUI state from a dictionary."""
        self._path_ctrl.data_path_edit.setText(form.get("data_path", ""))
        self._path_ctrl.out_path_edit.setText(form.get("out_path", ""))
        self._path_ctrl.runs_edit.setText(form.get("runs", ""))

        self._run_ctrl.start_t_edit.setText(str(form.get("start_t", "0.0")))
        self._run_ctrl.end_t_edit.setText(str(form.get("end_t", "1e20")))
        self._run_ctrl.time_avg_cb.setChecked(form.get("time_avg", False))
        self._run_ctrl.only_last_cb.setChecked(form.get("only_last", False))
        self._run_ctrl.sortmeth_edit.setText(str(form.get("sortmeth", "0")))
        self._run_ctrl.sparsefac_edit.setText(str(form.get("sparsefac", "1")))

        lref_idx = form.get("lref_index", 0)
        if lref_idx < self._run_ctrl.lref_combo.count():
            self._run_ctrl.lref_combo.setCurrentIndex(lref_idx)

        out_fmt = form.get("out_format")
        if out_fmt:
            self._out_ctrl.set_out_format(out_fmt)

        tabs_state = form.get("tabs")
        if tabs_state:
            self._tab_mgr.set_form_state(tabs_state)

        # Trigger data path reload
        data_path = form.get("data_path", "")
        if data_path:
            self._on_data_path_changed(data_path)

    def _save_form_to_path(self, path: Path) -> None:
        form = self._get_form_dict()
        path.write_text(json.dumps(form, indent=2))

    def _load_form_from_path(self, path: Path) -> None:
        form = json.loads(path.read_text())
        self._set_form_dict(form)

    def _save_form(self) -> None:
        FORMS_DIR.mkdir(parents=True, exist_ok=True)
        self._save_form_to_path(LAST_FORM)
        self.statusBar().showMessage(f"Form saved to {LAST_FORM}")

    def _save_form_as(self) -> None:
        FORMS_DIR.mkdir(parents=True, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(
            self, "Save form", str(FORMS_DIR), "JSON files (*.json)",
        )
        if path:
            self._save_form_to_path(Path(path))
            self.statusBar().showMessage(f"Form saved to {path}")

    def _load_form(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Load form", str(FORMS_DIR), "JSON files (*.json)",
        )
        if path:
            try:
                self._load_form_from_path(Path(path))
                self.statusBar().showMessage(f"Form loaded from {path}")
            except Exception as e:
                QMessageBox.warning(self, "Load Error", str(e))

    def _clear_form(self) -> None:
        self._path_ctrl.data_path_edit.clear()
        self._path_ctrl.out_path_edit.clear()
        self._path_ctrl.runs_edit.clear()
        self._run_ctrl.start_t_edit.setText("0.0")
        self._run_ctrl.end_t_edit.setText("1e20")
        self._run_ctrl.time_avg_cb.setChecked(False)
        self._run_ctrl.only_last_cb.setChecked(False)
        self._run_ctrl.sortmeth_edit.setText("0")
        self._run_ctrl.sparsefac_edit.setText("1")
        self._tab_mgr.clear_all()
        self._plot.clear()
        self.statusBar().showMessage("Form cleared")

    def closeEvent(self, event) -> None:
        """Auto-save form state before closing."""
        try:
            FORMS_DIR.mkdir(parents=True, exist_ok=True)
            self._save_form_to_path(LAST_FORM)
        except Exception:
            pass  # Don't prevent closing on save failure
        super().closeEvent(event)
