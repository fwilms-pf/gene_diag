"""ITM HDF5 output diagnostic plugin.

Transpiled from IDL prog/itmhdf5.pro.

Creates an HDF5 output file according to ITM (Integrated Tokamak
Modelling) specifications for interoperability with other simulation
codes in the ITM framework.
"""

from __future__ import annotations

from typing import Any

from gene_diag.lib.mom_lib import fft_format
from gene_diag.plugins.base import (
    DiagInfo,
    DiagType,
    DiagnosticPlugin,
    ExternalVar,
)


class Itmhdf5Plugin(DiagnosticPlugin):
    """ITM HDF5 output writer.

    Produces HDF5 files conforming to the ITM data specification,
    enabling data exchange with other ITM-compatible codes.
    """

    @classmethod
    def info(cls) -> DiagInfo:
        return DiagInfo(
            diag_type=DiagType.MOM_UNI,
            title="ITM HDF5 output",
            help_text=(
                "Creates an HDF5 output file according to ITM specifications"
            ),
            ext_vars=[],
        )

    def init(self) -> None:
        print("itmhdf5: not yet fully implemented")

    def loop(self) -> None:
        print("itmhdf5: not yet fully implemented")

    def output(self) -> None:
        print("itmhdf5: not yet fully implemented")
