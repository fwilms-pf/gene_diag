# GENE Diagnostics - Python/PyQt6 Port

## Overview

Python port of the GENE gyrokinetic code diagnostics tool, originally written in IDL
(~36K lines across 80 files). The IDL source lives at:
`/home/fwilms/GENE/gene-release-3.0-diagnostics/diagnostics/`

- ~36K lines IDL across 80 files
- 50+ diagnostic plugins in `prog/`
- Core framework in `internal/` (15.8K lines)
- Plugin architecture: each diagnostic has `_info`, `_init`, `_loop`, `_output` stages

Target: `/home/fwilms/FUS3_monorepo/gene_diag/` -- PyQt6 + matplotlib + h5py

## Project Structure

```
gene_diag/
    __init__.py
    __main__.py                    # python -m gene_diag
    app.py                         # QApplication + MainWindow creation

    core/
        state.py                   # DiagState (replaces COMMON global_vars)
        parameters.py              # GENE parameter file parser (read_par)
        geometry.py                # Geometry I/O (read_geometry, tracer)
        grids.py                   # Grid computation (kx, ky, z arrays)
        config.py                  # DiagConfig (diag.cfg)
        normalization.py           # Reference values (Lref, Tref, etc.)

    io/
        hdf5_reader.py             # HDF5 field/mom/energy reading
        binary_reader.py           # Legacy Fortran binary reading
        parameter_parser.py        # Key=value parameter file parser
        scanlog_reader.py          # Scan log parsing
        file_path.py               # File path resolution

    lib/
        mom_lib.py                 # Momentum/field data loop + FFTs
        nrg_lib.py                 # Energy nrg loop
        scan_lib.py                # Scan analysis loop
        energy_lib.py              # Energy balance loop
        vsp_lib.py                 # Velocity space loop
        srcmom_lib.py              # Source moments loop
        nlt_lib.py                 # Nonlinear transfer loop
        chpt_lib.py                # Checkpoint loop
        triplet_lib.py             # Triplet loop
        extended_lib.py            # Extended loop
        tools.py                   # Utilities (formatting, time_avg, etc.)
        data_loop.py               # Main data loop orchestrator

    plugins/
        base.py                    # DiagnosticPlugin ABC
        registry.py                # Plugin discovery + registration
        timetrace.py               # (54 plugin files total)
        fluxspectra.py
        growthrates.py
        ...

    output/
        device.py                  # OutputDevice (ASCII/HDF5/PS/PNG)
        ascii_writer.py
        hdf5_writer.py

    gui/
        main_window.py             # QMainWindow
        plot_widget.py             # Embedded matplotlib FigureCanvas
        diag_table.py              # Diagnostic selection table
        tab_manager.py             # Tabbed diagnostic types
        path_controls.py           # Data/output path widgets
        run_controls.py            # Run, time, species controls
        output_controls.py         # Output format checkboxes

    cli/
        runner.py                  # CLI batch mode

    tests/
        ...
```

## Key Architecture Decisions

### 1. State Management
IDL uses `COMMON global_vars` block (~40 shared variables). Replace with a single
`DiagState` dataclass passed explicitly to all functions. Sub-structures:
`GeneParameters`, `SpeciesInfo`, `GeometryData`, `SeriesState`, `GUIState`.

### 2. Plugin System
IDL discovers plugins by scanning `prog/*.pro` and calling `name_info()`. Python uses
`importlib` to scan `plugins/`, each module exports a `DiagnosticPlugin` subclass with
`info()`, `init()`, `loop()`, `output()` methods.

### 3. GUI Mapping
| IDL Widget | PyQt6 Widget |
|---|---|
| `WIDGET_BASE` | `QWidget` / `QMainWindow` |
| `WIDGET_DRAW` | `FigureCanvasQTAgg` (matplotlib) |
| `WIDGET_TAB` | `QTabWidget` |
| `WIDGET_TABLE` | `QTableWidget` |
| `WIDGET_BUTTON` | `QPushButton` |
| `WIDGET_TEXT` | `QLineEdit` |
| `WIDGET_DROPLIST` | `QComboBox` |
| `XMANAGER` | `QApplication.exec()` |

### 4. Abort/Interrupt
The IDL tool uses `CURSOR, /NOWAIT` + `!MOUSE.button` to let users abort running loops
by clicking in the plot window. The Python port uses `threading.Event` on `DiagState`:
- All time-stepping loops check `state.abort_requested.is_set()` at each iteration
- GUI: Start button becomes Abort while running; click sets the event
- CLI: SIGINT handler (Ctrl+C) sets the event for graceful abort
- `data_loop()` skips the output stage when abort is detected

### 5. Plotting
matplotlib embedded in Qt via `FigureCanvasQTAgg`. IDL plot commands map directly:
- `PLOT` -> `ax.plot()`
- `CONTOUR` -> `ax.contour()`
- `!P.MULTI` -> `fig.add_subplot()`

### 6. Data I/O
- h5py for HDF5 (replaces IDL H5F_OPEN/H5D_READ)
- numpy for Fortran binary (replaces READU)
- numpy.fft for FFTs (note: different normalization conventions from IDL)

## Phased Implementation

### Phase 1: Core Infrastructure
**Files**: `core/state.py`, `io/parameter_parser.py`, `core/parameters.py`,
`core/geometry.py`, `core/grids.py`, `core/normalization.py`, `io/hdf5_reader.py`,
`io/binary_reader.py`, `io/file_path.py`, `lib/tools.py`

**Source IDL**: `internal/global_vars.pro`, `internal/data_struct.pro`, `internal/tools.pro`

**Goal**: Parse GENE parameters, read geometry, compute grids. No GUI.

### Phase 2: Plugin System + Data Loops
**Files**: `plugins/base.py`, `plugins/registry.py`, `lib/mom_lib.py`, `lib/nrg_lib.py`,
`lib/scan_lib.py`, `lib/data_loop.py`, `output/device.py`, `cli/runner.py`

**Source IDL**: `internal/diag_struct.pro`, `internal/mom_lib.pro`, `internal/nrg_lib.pro`,
`internal/scan_lib.pro`, `internal/data_loop.pro`, `internal/out_device.pro`

**Goal**: Headless diagnostic execution via CLI.

### Phase 3: First 15 Diagnostics
Priority order: timetrace, fluxspectra, spectra, fluxprof, growthrates, frequency,
nrgsummary, nrgtstep, slice, cont, zprofile, fluxzprofile, energycont, energyspect, nrgscan

**Source IDL**: corresponding `prog/*.pro` files

**Goal**: Most-used diagnostics produce correct output via CLI.

### Phase 4: PyQt6 GUI
**Files**: all `gui/*.py` files

**Source IDL**: `internal/gui.pro` (2226 lines)

**Goal**: Full interactive GUI with plot display, tabbed diagnostics, parameter editing.

### Phase 5: Remaining ~39 Diagnostics
All remaining `prog/*.pro` plugins + supporting libs (`energy_lib.py`, `vsp_lib.py`,
`nlt_lib.py`, etc.)

**Goal**: Feature parity with IDL tool.

### Phase 6: Polish
Session save/load, path history, custom diagnostics, error handling, progress bars.

## Critical IDL-to-Python Translation Patterns

| IDL | Python |
|---|---|
| `COMMON global_vars` | `state: DiagState` parameter |
| `PTR_NEW(data)` / `*ptr` | Direct Python references |
| `CALL_FUNCTION(name)` | `getattr(module, name)()` |
| `FILE_SEARCH('prog/*.pro')` | `importlib` module scanning |
| `H5F_OPEN` / `H5D_READ` | `h5py.File()` |
| `FFT(data)` | `numpy.fft.fft(data)` (adjust normalization!) |
| `TOTAL(arr, dim)` | `np.sum(arr, axis=dim)` |
| `REFORM(arr, dims)` | `arr.reshape(dims)` |
| IDL text markup (`!U`, `!D`, `!7`) | matplotlib mathtext/TeX |

## Risks
1. **FFT normalization**: IDL and numpy use different conventions -- must test carefully
2. **Fortran binary endianness**: Binary reader must handle both endiannesses + record markers
3. **IDL text formatting**: `!U`/`!D`/`!7` markup needs a converter to matplotlib mathtext
4. **GUI thread blocking**: Use `QThread` for long computations to keep GUI responsive

## Verification
- Compare Python output (.dat files) against IDL output for the same GENE dataset
- No test data available yet; infrastructure-first approach
- Unit tests for parameter parsing, grid computation, geometry I/O

## Running

```bash
python -m gene_diag              # Launch GUI
python -m gene_diag --cli PATH   # CLI batch mode
```

## Dependencies

numpy, scipy, h5py, matplotlib, PyQt6
