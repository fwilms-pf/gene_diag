"""Tabbed diagnostic type manager.

Transpiled from the WIDGET_TAB portion of IDL gui.pro.
Creates one tab per diagnostic category (mom lin, mom nl, nrg, scan,
energy, etc.), each containing a DiagTable widget.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PyQt6.QtWidgets import QTabWidget, QWidget

from gene_diag.gui.diag_table import DiagTable
from gene_diag.plugins.base import DiagnosticPlugin
from gene_diag.plugins.registry import PluginRegistry

if TYPE_CHECKING:
    from gene_diag.core.state import DiagState


# Display order for tabs (matches IDL convention)
TAB_ORDER = [
    "mom lin", "mom nl", "nrg", "scan", "energy",
    "vsp", "nlt", "chpt", "extended", "srcmom",
    "mom global", "triplet",
]


class TabManager(QTabWidget):
    """QTabWidget with one DiagTable per diagnostic category.

    Discovers plugins via PluginRegistry and creates tabs for each
    category that has at least one diagnostic.
    """

    def __init__(
        self,
        registry: PluginRegistry,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._registry = registry
        self._tables: dict[str, DiagTable] = {}

        # Create tabs in display order
        for tab_name in TAB_ORDER:
            tab = registry.get_tab(tab_name)
            if tab is None or tab.n_diags == 0:
                continue
            table = DiagTable(tab.diagnostics, parent=self)
            self._tables[tab_name] = table
            self.addTab(table, tab_name)

        # Add any remaining tabs not in TAB_ORDER
        for tab_name, tab in sorted(registry.tabs.items()):
            if tab_name not in self._tables and tab.n_diags > 0:
                table = DiagTable(tab.diagnostics, parent=self)
                self._tables[tab_name] = table
                self.addTab(table, tab_name)

    @property
    def current_tab_name(self) -> str:
        """Name of the currently active tab."""
        idx = self.currentIndex()
        if idx < 0:
            return ""
        return self.tabText(idx)

    def current_table(self) -> DiagTable | None:
        """Return the DiagTable for the current tab."""
        return self._tables.get(self.current_tab_name)

    def get_selected_plugins(
        self, state: DiagState,
    ) -> tuple[str, list[DiagnosticPlugin]]:
        """Instantiate selected plugins from the current tab.

        Returns (tab_name, list_of_plugin_instances).
        Each plugin has its ext_vars populated from the table values.
        """
        tab_name = self.current_tab_name
        table = self._tables.get(tab_name)
        if table is None:
            return tab_name, []

        selected_entries = table.get_selected_entries()
        ext_var_values = table.get_ext_var_values()

        plugins: list[DiagnosticPlugin] = []
        for entry in selected_entries:
            plugin = entry.plugin_class(state)
            plugin.selected = True

            # Set ext_vars from table values
            plugin.set_external_vars()
            diag_vars = ext_var_values.get(entry.name, {})
            for var_name, val_str in diag_vars.items():
                plugin.ext_vars[var_name] = _convert_value(val_str)

            plugins.append(plugin)

        return tab_name, plugins

    def clear_all(self) -> None:
        """Clear selections and reset ext_vars in all tabs."""
        for table in self._tables.values():
            table.clear_selections()

    def get_form_state(self) -> dict[str, Any]:
        """Serialize all tab states for form save."""
        return {
            "current_tab": self.current_tab_name,
            "tabs": {
                name: table.get_form_state()
                for name, table in self._tables.items()
            },
        }

    def set_form_state(self, form: dict[str, Any]) -> None:
        """Restore all tab states from form load."""
        tabs_state = form.get("tabs", {})
        for name, table in self._tables.items():
            if name in tabs_state:
                table.set_form_state(tabs_state[name])

        # Restore active tab
        target_tab = form.get("current_tab", "")
        for i in range(self.count()):
            if self.tabText(i) == target_tab:
                self.setCurrentIndex(i)
                break


def _convert_value(val_str: str) -> Any:
    """Convert a table cell string to a typed value."""
    if not val_str:
        return ""
    try:
        return int(val_str)
    except ValueError:
        pass
    try:
        return float(val_str)
    except ValueError:
        pass
    return val_str
