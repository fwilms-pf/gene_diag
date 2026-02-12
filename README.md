# GENE Diagnostics (gene_diag)

Python/PyQt6 port of the GENE gyrokinetic code diagnostics tool, originally written in IDL.

## Overview

This package provides diagnostic analysis tools for [GENE](http://genecode.org/) (Gyrokinetic Electromagnetic Numerical Experiment) simulation output. It includes:

- **50+ diagnostic plugins** for analyzing simulation data
- **GUI interface** (PyQt6) for interactive exploration
- **CLI mode** for batch processing
- Support for HDF5 and legacy Fortran binary formats

## Installation

```bash
pip install -e .
```

### Dependencies

- numpy
- scipy
- h5py
- matplotlib
- PyQt6

## Usage

### GUI Mode

```bash
python -m gene_diag
```

### CLI Mode

```bash
python -m gene_diag --cli /path/to/gene/output
```

## Diagnostic Types

| Type | Description |
|------|-------------|
| MOM | Field/moment diagnostics (phi, A_par, etc.) |
| NRG | Energy balance diagnostics |
| VSP | Velocity space diagnostics |
| NLT | Nonlinear transfer diagnostics |
| ENERGY | Spectrally-resolved energy diagnostics |
| SRCMOM | Source moment diagnostics |
| TRIPLET | Triplet interaction diagnostics |
| CHPT | Checkpoint file analysis |
| EXTENDED | Extended diagnostics (SVD analysis) |

## Project Structure

```
gene_diag/
    core/           # State management, parameters, geometry
    io/             # File readers (HDF5, binary, parameters)
    lib/            # Data loop libraries (mom, nrg, energy, nlt, etc.)
    plugins/        # Diagnostic plugin implementations
    gui/            # PyQt6 GUI components
    cli/            # Command-line interface
    output/         # Output writers (ASCII, HDF5, figures)
```

## Aborting Running Diagnostics

- **GUI**: Click the **Abort** button (the Start button toggles to Abort while diagnostics are running). The current time step finishes, then the loop exits cleanly.
- **CLI**: Press **Ctrl+C**. The diagnostic loop will finish the current step and exit gracefully.

## Plugin Architecture

Each diagnostic is implemented as a plugin with four stages:

1. **info()** - Metadata and external variables
2. **init()** - Initialization and data requests
3. **loop()** - Per-timestep processing
4. **output()** - Final output generation

## License

Copyright (c) 2024-2025 Proxima Fusion

## Acknowledgments

This is a Python port of the original IDL diagnostics tool developed for the GENE code.
