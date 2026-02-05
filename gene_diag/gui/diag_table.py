"""Diagnostic selection table widget.

Transpiled from the WIDGET_TABLE portion of IDL gui.pro /
create_diag_table / gui_main_event table-handling code.

Each row represents one diagnostic plugin. Columns:
  0 - "?" help button
  1 - Diagnostic title (read-only)
  2 - Selection toggle ("X" / "")
  3+ - External variable values (editable)
"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gene_diag.plugins.registry import DiagEntry


class _HelpDialog(QDialog):
    """Modeless, resizable help dialog shared across all DiagTable instances."""

    _instance: _HelpDialog | None = None

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Help")
        self.setMinimumSize(350, 120)
        self.resize(450, 250)

        layout = QVBoxLayout(self)
        self._label = QLabel()
        self._label.setWordWrap(True)
        self._label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        self._label.setTextFormat(Qt.TextFormat.PlainText)
        self._label.setMargin(8)
        layout.addWidget(self._label)
        layout.addStretch()

        from PyQt6.QtWidgets import QDialogButtonBox
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btn_box.accepted.connect(self.close)
        layout.addWidget(btn_box)

    def show_help(self, title: str, text: str) -> None:
        self.setWindowTitle(f"Help: {title}")
        self._label.setText(text)
        self.adjustSize()
        self.show()
        self.raise_()
        self.activateWindow()

    @classmethod
    def instance(cls, parent: QWidget | None = None) -> _HelpDialog:
        if cls._instance is None or not cls._instance.isVisible():
            cls._instance = cls(parent)
        return cls._instance


class DiagTable(QTableWidget):
    """QTableWidget for diagnostic selection and parameter editing.

    Mirrors the IDL per-tab WIDGET_TABLE with columns for help,
    title, selection, and ext_vars.
    """

    selection_changed = pyqtSignal()

    def __init__(
        self,
        entries: list[DiagEntry],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._entries = entries
        self._max_params = max((e.n_ext_vars for e in entries), default=0)

        n_cols = 3 + self._max_params
        self.setColumnCount(n_cols)
        self.setRowCount(len(entries))

        # Header labels
        headers = ["?", "Diagnostic", "Sel"]
        for i in range(self._max_params):
            headers.append(f"Param {i + 1}")
        self.setHorizontalHeaderLabels(headers)

        # Column widths
        self.setColumnWidth(0, 30)
        self.setColumnWidth(1, 180)
        self.setColumnWidth(2, 30)
        for i in range(self._max_params):
            self.setColumnWidth(3 + i, 100)

        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(False)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        # Populate rows
        for row, entry in enumerate(entries):
            self._populate_row(row, entry)

        # Connect cell click
        self.cellClicked.connect(self._on_cell_clicked)
        self.cellChanged.connect(self._on_cell_changed)

        # Connect row selection to update header labels
        self.currentCellChanged.connect(self._on_current_cell_changed)

    def _populate_row(self, row: int, entry: DiagEntry) -> None:
        """Fill one row with diagnostic data."""
        # Column 0: help button
        item_help = QTableWidgetItem("?")
        item_help.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_help.setFlags(
            Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        )
        self.setItem(row, 0, item_help)

        # Column 1: title
        item_title = QTableWidgetItem(entry.title)
        item_title.setFlags(
            Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        )
        self.setItem(row, 1, item_title)

        # Column 2: selection toggle
        item_sel = QTableWidgetItem("")
        item_sel.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_sel.setFlags(
            Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        )
        self.setItem(row, 2, item_sel)

        # Columns 3+: ext_var values
        info = entry.plugin_class.info()
        for i, ev in enumerate(info.ext_vars):
            item = QTableWidgetItem(str(ev.default))
            item.setFlags(
                Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsEditable
            )
            self.setItem(row, 3 + i, item)

    def _on_cell_clicked(self, row: int, col: int) -> None:
        """Handle cell clicks for help and selection toggle."""
        if col == 0:
            # Show help in shared modeless dialog
            entry = self._entries[row]
            dlg = _HelpDialog.instance(self.window())
            dlg.show_help(entry.title, entry.help_text)
        elif col == 2:
            # Toggle selection
            item = self.item(row, 2)
            if item is not None:
                current = item.text()
                item.setText("" if current == "X" else "X")
                self.selection_changed.emit()

    def _on_cell_changed(self, row: int, col: int) -> None:
        """Track parameter edits."""
        # ext_var changes are read at start time; no immediate action needed

    def _on_current_cell_changed(
        self, row: int, col: int, prev_row: int, prev_col: int,
    ) -> None:
        """Update column headers to show parameter names for current row."""
        if row < 0 or row >= len(self._entries):
            return
        entry = self._entries[row]
        info = entry.plugin_class.info()
        for i in range(self._max_params):
            if i < len(info.ext_vars):
                self.setHorizontalHeaderItem(
                    3 + i,
                    QTableWidgetItem(info.ext_vars[i].name),
                )
            else:
                self.setHorizontalHeaderItem(
                    3 + i,
                    QTableWidgetItem(""),
                )

    def get_selected_entries(self) -> list[DiagEntry]:
        """Return all DiagEntry objects whose row is selected (X)."""
        selected = []
        for row, entry in enumerate(self._entries):
            item = self.item(row, 2)
            if item is not None and item.text() == "X":
                selected.append(entry)
        return selected

    def get_ext_var_values(self) -> dict[str, dict[str, str]]:
        """Return ext_var values for all diagnostics.

        Returns {diag_name: {var_name: value_string}}.
        """
        result: dict[str, dict[str, str]] = {}
        for row, entry in enumerate(self._entries):
            info = entry.plugin_class.info()
            vals: dict[str, str] = {}
            for i, ev in enumerate(info.ext_vars):
                item = self.item(row, 3 + i)
                if item is not None:
                    vals[ev.name] = item.text()
            result[entry.name] = vals
        return result

    def set_selection(self, diag_name: str, selected: bool) -> None:
        """Set the selection state for a diagnostic by name."""
        for row, entry in enumerate(self._entries):
            if entry.name == diag_name:
                item = self.item(row, 2)
                if item is not None:
                    item.setText("X" if selected else "")
                break

    def set_ext_var_value(
        self, diag_name: str, var_name: str, value: str,
    ) -> None:
        """Set an ext_var value for a diagnostic by name."""
        for row, entry in enumerate(self._entries):
            if entry.name == diag_name:
                info = entry.plugin_class.info()
                for i, ev in enumerate(info.ext_vars):
                    if ev.name == var_name:
                        item = self.item(row, 3 + i)
                        if item is not None:
                            item.setText(value)
                        break
                break

    def clear_selections(self) -> None:
        """Deselect all diagnostics and reset ext_var values to defaults."""
        for row, entry in enumerate(self._entries):
            item = self.item(row, 2)
            if item is not None:
                item.setText("")
            info = entry.plugin_class.info()
            for i, ev in enumerate(info.ext_vars):
                item = self.item(row, 3 + i)
                if item is not None:
                    item.setText(str(ev.default))
        self.selection_changed.emit()

    def get_form_state(self) -> list[dict[str, Any]]:
        """Serialize table state for form save."""
        state = []
        for row, entry in enumerate(self._entries):
            sel_item = self.item(row, 2)
            selected = sel_item is not None and sel_item.text() == "X"
            info = entry.plugin_class.info()
            ext_vals = {}
            for i, ev in enumerate(info.ext_vars):
                item = self.item(row, 3 + i)
                if item is not None:
                    ext_vals[ev.name] = item.text()
            state.append({
                "name": entry.name,
                "selected": selected,
                "ext_vars": ext_vals,
            })
        return state

    def set_form_state(self, form_state: list[dict[str, Any]]) -> None:
        """Restore table state from form load."""
        name_to_state = {s["name"]: s for s in form_state}
        for row, entry in enumerate(self._entries):
            s = name_to_state.get(entry.name)
            if s is None:
                continue
            sel_item = self.item(row, 2)
            if sel_item is not None:
                sel_item.setText("X" if s.get("selected") else "")
            for var_name, val in s.get("ext_vars", {}).items():
                info = entry.plugin_class.info()
                for i, ev in enumerate(info.ext_vars):
                    if ev.name == var_name:
                        item = self.item(row, 3 + i)
                        if item is not None:
                            item.setText(str(val))
                        break
