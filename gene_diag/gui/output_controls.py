"""Output format controls and action buttons.

Transpiled from the bottom-right portion of IDL gui.pro: output
format checkboxes (ASCII, H5, PostScript, PNG), action buttons
(Start, Save, Load, Clear, Exit), and quick-access info buttons
(NRG Data, Series Info, Reference Values, Geometry).
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QHBoxLayout,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class OutputControls(QGroupBox):
    """Output format checkboxes and action buttons.

    Signals
    -------
    start_clicked()
        Start button pressed.
    load_clicked()
        Load form button pressed.
    save_clicked()
        Save form button pressed.
    save_as_clicked()
        Save As button pressed.
    clear_clicked()
        Clear form button pressed.
    nrg_data_clicked()
        NRG Data info button pressed.
    series_info_clicked()
        Series Info button pressed.
    ref_values_clicked()
        Reference Values button pressed.
    geometry_clicked()
        Geometry button pressed.
    exit_clicked()
        Exit button pressed.
    """

    start_clicked = pyqtSignal()
    abort_clicked = pyqtSignal()
    load_clicked = pyqtSignal()
    save_clicked = pyqtSignal()
    save_as_clicked = pyqtSignal()
    clear_clicked = pyqtSignal()
    nrg_data_clicked = pyqtSignal()
    series_info_clicked = pyqtSignal()
    ref_values_clicked = pyqtSignal()
    geometry_clicked = pyqtSignal()
    recent_ps_clicked = pyqtSignal()
    ps_files_clicked = pyqtSignal()
    exit_clicked = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Output", parent)

        layout = QVBoxLayout(self)

        # --- Output format ---
        fmt_group = QGroupBox("Format")
        fmt_layout = QHBoxLayout(fmt_group)
        self.cb_dat = QCheckBox("ASCII (.dat)")
        self.cb_dat.setChecked(True)
        self.cb_h5 = QCheckBox("HDF5")
        self.cb_png = QCheckBox("PNG")
        self.cb_ps = QCheckBox("PostScript")
        fmt_layout.addWidget(self.cb_dat)
        fmt_layout.addWidget(self.cb_h5)
        fmt_layout.addWidget(self.cb_png)
        fmt_layout.addWidget(self.cb_ps)
        layout.addWidget(fmt_group)

        # --- Info buttons ---
        info_layout = QHBoxLayout()
        btn_nrg = QPushButton("NRG Data")
        btn_nrg.clicked.connect(self.nrg_data_clicked.emit)
        info_layout.addWidget(btn_nrg)

        btn_series = QPushButton("Series Info")
        btn_series.clicked.connect(self.series_info_clicked.emit)
        info_layout.addWidget(btn_series)

        btn_ref = QPushButton("Ref. Values")
        btn_ref.clicked.connect(self.ref_values_clicked.emit)
        info_layout.addWidget(btn_ref)

        btn_geom = QPushButton("Geometry")
        btn_geom.clicked.connect(self.geometry_clicked.emit)
        info_layout.addWidget(btn_geom)

        layout.addLayout(info_layout)

        # --- PS file buttons ---
        ps_layout = QHBoxLayout()

        self.btn_recent_ps = QPushButton("Recent PS")
        self.btn_recent_ps.clicked.connect(self.recent_ps_clicked.emit)
        self.btn_recent_ps.setEnabled(False)  # Enabled when PS files generated
        ps_layout.addWidget(self.btn_recent_ps)

        btn_ps_files = QPushButton("PS Files")
        btn_ps_files.clicked.connect(self.ps_files_clicked.emit)
        ps_layout.addWidget(btn_ps_files)

        layout.addLayout(ps_layout)

        # --- Action buttons ---
        action_layout = QHBoxLayout()

        self.btn_start = QPushButton("Start")
        self.btn_start.setStyleSheet(
            "QPushButton { font-weight: bold; padding: 6px 16px; }"
        )
        self.btn_start.clicked.connect(self.start_clicked.emit)
        action_layout.addWidget(self.btn_start)

        btn_load = QPushButton("Load")
        btn_load.clicked.connect(self.load_clicked.emit)
        action_layout.addWidget(btn_load)

        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self.save_clicked.emit)
        action_layout.addWidget(btn_save)

        btn_saveas = QPushButton("Save As")
        btn_saveas.clicked.connect(self.save_as_clicked.emit)
        action_layout.addWidget(btn_saveas)

        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(self.clear_clicked.emit)
        action_layout.addWidget(btn_clear)

        btn_exit = QPushButton("Exit")
        btn_exit.clicked.connect(self.exit_clicked.emit)
        action_layout.addWidget(btn_exit)

        layout.addLayout(action_layout)

        # --- Progress bar ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)

    def set_progress(self, current: int, total: int) -> None:
        """Update the progress bar with step counts.

        Parameters
        ----------
        current : current step number
        total : total steps, or 0 for indeterminate mode
        """
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(current)
            self.progress_bar.setFormat(f"Step {current}/{total}")
        else:
            self.progress_bar.setRange(0, 0)  # indeterminate
            self.progress_bar.setFormat(f"Step {current}")
        self.progress_bar.setVisible(True)

    def set_progress_indeterminate(self) -> None:
        """Show a busy/indeterminate progress bar."""
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setFormat("")
        self.progress_bar.setVisible(True)

    def reset_progress(self) -> None:
        """Hide and reset the progress bar."""
        self.progress_bar.setVisible(False)
        self.progress_bar.reset()

    def get_out_format(self) -> list[bool]:
        """Return [dat, h5, png, ps] flags."""
        return [
            self.cb_dat.isChecked(),
            self.cb_h5.isChecked(),
            self.cb_png.isChecked(),
            self.cb_ps.isChecked(),
        ]

    def set_out_format(self, flags: list[bool]) -> None:
        """Set output format checkboxes."""
        if len(flags) >= 4:
            self.cb_dat.setChecked(flags[0])
            self.cb_h5.setChecked(flags[1])
            self.cb_png.setChecked(flags[2])
            self.cb_ps.setChecked(flags[3])

    def set_running(self, running: bool) -> None:
        """Toggle Start/Abort button during execution."""
        if running:
            self.btn_start.setText("Abort")
            try:
                self.btn_start.clicked.disconnect()
            except TypeError:
                pass
            self.btn_start.clicked.connect(self.abort_clicked.emit)
            self.set_progress_indeterminate()
        else:
            self.btn_start.setText("Start")
            try:
                self.btn_start.clicked.disconnect()
            except TypeError:
                pass
            self.btn_start.clicked.connect(self.start_clicked.emit)
            self.reset_progress()

    def set_recent_ps(self, ps_files: list[str]) -> None:
        """Store recent PS file paths and enable the button."""
        self._recent_ps_files = ps_files
        self.btn_recent_ps.setEnabled(bool(ps_files))

    def get_recent_ps(self) -> list[str]:
        """Return list of recent PS file paths."""
        return getattr(self, "_recent_ps_files", [])
