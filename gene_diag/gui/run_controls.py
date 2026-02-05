"""Run controls: time range, species selection, normalization.

Transpiled from the middle-right portion of IDL gui.pro: start/end
time fields, time_avg/only_last checkboxes, species bgroup,
normalization droplists, sort method, sparse factor.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    from gene_diag.core.state import DiagState, SpeciesInfo


class RunControls(QGroupBox):
    """Controls for time range, species, normalization, and run options.

    Signals
    -------
    time_range_changed(float, float)
        Emitted when start or end time changes.
    """

    time_range_changed = pyqtSignal(float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Run Settings", parent)

        layout = QVBoxLayout(self)

        # --- Time range ---
        time_group = QGroupBox("Time Range")
        time_layout = QGridLayout(time_group)

        time_layout.addWidget(QLabel("Start:"), 0, 0)
        self.start_t_edit = QLineEdit("0.0")
        self.start_t_edit.setFixedWidth(100)
        time_layout.addWidget(self.start_t_edit, 0, 1)
        self.btn_first = QPushButton("First")
        self.btn_first.setFixedWidth(50)
        self.btn_first.setToolTip("Set to first time step in data")
        time_layout.addWidget(self.btn_first, 0, 2)

        time_layout.addWidget(QLabel("End:"), 1, 0)
        self.end_t_edit = QLineEdit("1e20")
        self.end_t_edit.setFixedWidth(100)
        time_layout.addWidget(self.end_t_edit, 1, 1)
        self.btn_last = QPushButton("Last")
        self.btn_last.setFixedWidth(50)
        self.btn_last.setToolTip("Set to last time step in data")
        time_layout.addWidget(self.btn_last, 1, 2)

        # Checkboxes
        self.time_avg_cb = QCheckBox("Time average")
        time_layout.addWidget(self.time_avg_cb, 0, 3)
        self.only_last_cb = QCheckBox("Only last step")
        time_layout.addWidget(self.only_last_cb, 1, 3)

        layout.addWidget(time_group)

        # --- Sort method and sparse factor ---
        misc_layout = QHBoxLayout()
        misc_layout.addWidget(QLabel("Sort method:"))
        self.sortmeth_edit = QLineEdit("0")
        self.sortmeth_edit.setFixedWidth(40)
        misc_layout.addWidget(self.sortmeth_edit)
        misc_layout.addSpacing(10)
        misc_layout.addWidget(QLabel("Sparse factor:"))
        self.sparsefac_edit = QLineEdit("1")
        self.sparsefac_edit.setFixedWidth(40)
        misc_layout.addWidget(self.sparsefac_edit)
        misc_layout.addStretch()
        layout.addLayout(misc_layout)

        # --- Species selection ---
        self.species_group = QGroupBox("Species")
        self._species_layout = QHBoxLayout(self.species_group)
        self._species_cbs: list[QCheckBox] = []
        layout.addWidget(self.species_group)

        # --- Normalization ---
        norm_layout = QHBoxLayout()
        norm_layout.addWidget(QLabel("Normalize to:"))
        self.lref_combo = QComboBox()
        self.lref_combo.addItem("L_ref")
        norm_layout.addWidget(self.lref_combo)
        norm_layout.addStretch()
        layout.addLayout(norm_layout)

        # Signals
        self.start_t_edit.editingFinished.connect(self._emit_time_range)
        self.end_t_edit.editingFinished.connect(self._emit_time_range)

    def _emit_time_range(self) -> None:
        try:
            start = float(self.start_t_edit.text())
            end = float(self.end_t_edit.text())
            self.time_range_changed.emit(start, end)
        except ValueError:
            pass

    def update_species(self, species: list[SpeciesInfo]) -> None:
        """Rebuild species checkboxes from loaded parameters."""
        # Clear existing
        for cb in self._species_cbs:
            self._species_layout.removeWidget(cb)
            cb.deleteLater()
        self._species_cbs.clear()

        # Create new checkboxes
        for i, sp in enumerate(species):
            label = sp.name if sp.name else f"species {i}"
            cb = QCheckBox(label)
            cb.setChecked(True)
            self._species_cbs.append(cb)
            self._species_layout.addWidget(cb)

    def update_lref_options(self, species: list[SpeciesInfo]) -> None:
        """Rebuild Lref normalization options from species data."""
        self.lref_combo.clear()
        self.lref_combo.addItem("L_ref")

        for sp in species:
            if sp.omt != 0.0:
                self.lref_combo.addItem(f"L_T_{sp.name}")
            if sp.omn != 0.0:
                self.lref_combo.addItem(f"L_n_{sp.name}")

        self.lref_combo.addItem("R_0")
        self.lref_combo.addItem("a")

    def get_selected_species(self) -> list[int]:
        """Return indices of selected species."""
        return [i for i, cb in enumerate(self._species_cbs) if cb.isChecked()]

    @property
    def start_t(self) -> float:
        try:
            return float(self.start_t_edit.text())
        except ValueError:
            return 0.0

    @property
    def end_t(self) -> float:
        try:
            return float(self.end_t_edit.text())
        except ValueError:
            return 1e20

    @property
    def sortmeth(self) -> int:
        try:
            return int(self.sortmeth_edit.text())
        except ValueError:
            return 0

    @property
    def sparsefac(self) -> int:
        try:
            return int(self.sparsefac_edit.text())
        except ValueError:
            return 1
