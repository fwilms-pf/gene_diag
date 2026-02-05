"""Path and run selection controls.

Transpiled from the path/run portion of IDL gui.pro (right side,
top region): data_path, out_path, runs selection, and path
navigation history.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)


class PathControls(QGroupBox):
    """Controls for selecting data path, output path, and run labels.

    Signals
    -------
    data_path_changed(str)
        Emitted when the data path changes.
    out_path_changed(str)
        Emitted when the output path changes.
    runs_changed(str)
        Emitted when the run labels change.
    """

    data_path_changed = pyqtSignal(str)
    out_path_changed = pyqtSignal(str)
    runs_changed = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Paths", parent)

        layout = QGridLayout(self)

        # Row 0: Data path
        layout.addWidget(QLabel("Data path:"), 0, 0)
        self.data_path_edit = QLineEdit()
        self.data_path_edit.setPlaceholderText("/path/to/GENE/data")
        layout.addWidget(self.data_path_edit, 0, 1)
        btn_data = QPushButton("Browse")
        btn_data.setFixedWidth(70)
        btn_data.clicked.connect(self._browse_data_path)
        layout.addWidget(btn_data, 0, 2)

        # Path navigation buttons
        nav_widget = QWidget()
        nav_layout = QGridLayout(nav_widget)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(2)

        self._btn_back = QPushButton("<")
        self._btn_back.setFixedWidth(28)
        self._btn_back.setToolTip("Previous path")
        self._btn_back.clicked.connect(self._nav_back)
        nav_layout.addWidget(self._btn_back, 0, 0)

        self._btn_fwd = QPushButton(">")
        self._btn_fwd.setFixedWidth(28)
        self._btn_fwd.setToolTip("Next path")
        self._btn_fwd.clicked.connect(self._nav_forward)
        nav_layout.addWidget(self._btn_fwd, 0, 1)

        layout.addWidget(nav_widget, 0, 3)

        # Row 1: Output path
        layout.addWidget(QLabel("Output path:"), 1, 0)
        self.out_path_edit = QLineEdit()
        self.out_path_edit.setPlaceholderText("(default: data path)")
        layout.addWidget(self.out_path_edit, 1, 1)
        btn_out = QPushButton("Browse")
        btn_out.setFixedWidth(70)
        btn_out.clicked.connect(self._browse_out_path)
        layout.addWidget(btn_out, 1, 2)

        btn_eq = QPushButton("=")
        btn_eq.setFixedWidth(28)
        btn_eq.setToolTip("Set output path equal to data path")
        btn_eq.clicked.connect(self._set_out_equal_data)
        layout.addWidget(btn_eq, 1, 3)

        # Row 2: Run labels
        layout.addWidget(QLabel("Runs:"), 2, 0)
        self.runs_edit = QLineEdit()
        self.runs_edit.setPlaceholderText("auto-detect")
        layout.addWidget(self.runs_edit, 2, 1)
        btn_runs = QPushButton("Select")
        btn_runs.setFixedWidth(70)
        btn_runs.setToolTip("Select parameter files")
        btn_runs.clicked.connect(self._select_runs)
        layout.addWidget(btn_runs, 2, 2)

        # Signals from text edits
        self.data_path_edit.editingFinished.connect(self._on_data_path_edited)
        self.out_path_edit.editingFinished.connect(self._on_out_path_edited)
        self.runs_edit.editingFinished.connect(self._on_runs_edited)

        # Path history
        self._history: list[str] = []
        self._hist_pos: int = -1

    def _browse_data_path(self) -> None:
        current = self.data_path_edit.text() or str(Path.home())
        path = QFileDialog.getExistingDirectory(
            self, "Select GENE data directory", current,
        )
        if path:
            self.data_path_edit.setText(path)
            self._add_to_history(path)
            self.data_path_changed.emit(path)

    def _set_out_equal_data(self) -> None:
        """Set the output path equal to the current data path."""
        path = self.data_path_edit.text()
        if path:
            self.out_path_edit.setText(path)
            self.out_path_changed.emit(path)

    def _browse_out_path(self) -> None:
        current = self.out_path_edit.text() or self.data_path_edit.text() or str(Path.home())
        path = QFileDialog.getExistingDirectory(
            self, "Select output directory", current,
        )
        if path:
            self.out_path_edit.setText(path)
            self.out_path_changed.emit(path)

    def _select_runs(self) -> None:
        data_dir = self.data_path_edit.text() or str(Path.home())
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select parameter files",
            data_dir,
            "Parameter files (parameters*)",
        )
        if files:
            # Extract run labels from filenames
            labels = []
            for f in sorted(files):
                name = Path(f).name
                if name == "parameters.dat":
                    labels.append("dat")
                elif name.startswith("parameters_"):
                    labels.append(name.replace("parameters_", ""))
                elif name.endswith("_parameters"):
                    labels.append(name.replace("_parameters", ""))
                else:
                    labels.append(name)
            self.runs_edit.setText(",".join(labels))
            self.runs_changed.emit(",".join(labels))

    def _on_data_path_edited(self) -> None:
        path = self.data_path_edit.text()
        if path:
            self._add_to_history(path)
            self.data_path_changed.emit(path)

    def _on_out_path_edited(self) -> None:
        self.out_path_changed.emit(self.out_path_edit.text())

    def _on_runs_edited(self) -> None:
        self.runs_changed.emit(self.runs_edit.text())

    def _add_to_history(self, path: str) -> None:
        if self._history and self._history[self._hist_pos] == path:
            return
        self._hist_pos += 1
        self._history = self._history[: self._hist_pos]
        self._history.append(path)

    def _nav_back(self) -> None:
        if self._hist_pos > 0:
            self._hist_pos -= 1
            path = self._history[self._hist_pos]
            self.data_path_edit.setText(path)
            self.data_path_changed.emit(path)

    def _nav_forward(self) -> None:
        if self._hist_pos < len(self._history) - 1:
            self._hist_pos += 1
            path = self._history[self._hist_pos]
            self.data_path_edit.setText(path)
            self.data_path_changed.emit(path)

    @property
    def data_path(self) -> str:
        return self.data_path_edit.text()

    @property
    def out_path(self) -> str:
        return self.out_path_edit.text()

    @property
    def runs(self) -> str:
        return self.runs_edit.text()
