# GENE Diagnostics Transpilation Progress

## Phase 1: Core Infrastructure

### Complete
- [x] `io/parameter_parser.py` - Key=value parameter file parser
- [x] `core/state.py` - DiagState and sub-structures
- [x] `core/parameters.py` - GENE parameter handling (read_par)
- [x] `core/grids.py` - Grid computation (kx, ky, z)
- [x] `core/geometry.py` - Geometry I/O (read_geometry, tracer)
- [x] `core/normalization.py` - Reference values (Lref, Tref, etc.)
- [x] `core/config.py` - DiagConfig (diag.cfg)
- [x] `io/hdf5_reader.py` - HDF5 field/mom/energy reading
- [x] `io/binary_reader.py` - Legacy Fortran binary reading
- [x] `io/file_path.py` - File path resolution
- [x] `io/scanlog_reader.py` - Scan log parsing
- [x] `lib/tools.py` - Utility functions (incl. `get_var_string` for variable label mapping)

## Phase 2: Plugin System + Data Loops

### Complete
- [x] `plugins/base.py` - DiagnosticPlugin ABC with DiagType, DiagInfo, ExternalVar
- [x] `plugins/registry.py` - Plugin discovery via importlib, TabCategory management
- [x] `output/device.py` - ASCII/HDF5/PNG output (write_dat, write_h5, save_figure)
- [x] `lib/nrg_lib.py` - nrg renorm, read, loop, stat_avg_err, correlation time
- [x] `lib/mom_lib.py` - mom renorm, MomStruct, FFT, read steps (binary+HDF5), derived vars, mom_loop
- [x] `lib/data_loop.py` - Main data loop orchestrator (call_diags, data_loop dispatch)
- [x] `cli/runner.py` - CLI batch mode with argparse
- [x] `__main__.py` - Updated entry point dispatching to CLI runner

### Complete (Phase 5 loops)
- [x] `lib/scan_lib.py` - Scan plotting (scan_plot) and scan_loop in data_loop.py
- [x] `lib/energy_lib.py` - Energy balance loop
- [x] `lib/vsp_lib.py` - Velocity space loop
- [x] `lib/srcmom_lib.py` - Source moments loop
- [x] `lib/nlt_lib.py` - Nonlinear transfer loop
- [x] `lib/chpt_lib.py` - Checkpoint loop
- [x] `lib/triplet_lib.py` - Triplet loop
- [x] `lib/extended_lib.py` - Extended loop

## Phase 3: First 15 Diagnostics
- [x] timetrace
- [x] fluxspectra
- [x] spectra
- [x] fluxprof
- [x] growthrates
- [x] frequency
- [x] nrgsummary
- [x] nrgtstep
- [x] slice
- [x] cont
- [x] zprofile
- [x] fluxzprofile
- [x] energycont
- [x] energyspect
- [x] nrgscan

## Phase 4: PyQt6 GUI
- [x] `app.py` - QApplication factory, launches MainWindow
- [x] `gui/main_window.py` - QMainWindow with QSplitter layout, DiagWorker thread, form save/load
- [x] `gui/plot_widget.py` - Matplotlib FigureCanvas for NRG/geometry/info display
- [x] `gui/diag_table.py` - QTableWidget with help, selection toggle, editable ext_vars
- [x] `gui/tab_manager.py` - QTabWidget wrapping DiagTable per tab type
- [x] `gui/path_controls.py` - Data/output path selection with history navigation
- [x] `gui/run_controls.py` - Time range, species, normalization, sort/sparse
- [x] `gui/output_controls.py` - Output format checkboxes, action buttons, info buttons
- [x] `__main__.py` - Updated to launch GUI when no --cli flag

## Phase 5: Remaining Diagnostics (39 plugins -- COMPLETE)

**Total: 54 plugins registered across 12 tabs.**

### MOM diagnostics (full implementations)
- [x] nrgphas - NRG phase-space portraits
- [x] probdist - Probability distribution functions
- [x] bperp - B_perp fluctuation traces
- [x] zonal - Zonal flow diagnostic
- [x] phases - Cross-phase PDFs
- [x] corr - Spatial/temporal correlations
- [x] epar - Parallel electric field components
- [x] gamdiag - GAM diagnostic with Sugama/Gao-Zhou fits
- [x] ball - Ballooning mode structure

### MOM diagnostics (stubs -- require global run support or complex geometry)
- [x] magfline - Magnetic field lines (stub)
- [x] torus - Toroidal representation (stub)
- [x] itmhdf5 - ITM HDF5 output (stub)
- [x] rzfilter_signal - RZ Gaussian filter (stub)

### MOM_GLOBAL diagnostics (full implementations)
- [x] betaprofile - Beta profile (beta(x) vs beta_crit(x))
- [x] derivprof2D - 2D derivative profiles (flux-surface avg + radial derivatives)
- [x] fluxgrad - Flux-gradient relation (chi, D transport coefficients)
- [x] fluxprof2D - 2D flux profiles (ExB + electromagnetic fluxes vs x,t)
- [x] profile - Radial profiles (T, n, omega_T, omega_n per species)
- [x] spectra_y - Y spectra (ky/kx power spectra with power-law fits)

### SCAN diagnostics
- [x] fluxratios - Flux ratios
- [x] showscan - Show scan data
- [x] transmodscan - Transport model scan

### ENERGY diagnostics
- [x] energyrms - Root mean square
- [x] energyslice - Energy slices
- [x] etermssummary - Energy terms summary

### VSP diagnostics
- [x] vsp1 - Velocity space 1D
- [x] vspfpdiff - f-f0 distribution
- [x] vspnonmaxw - Non-Maxwellian
- [x] vspresolve - Velocity resolution
- [x] vspslice - Velocity space slice

### NLT diagnostics
- [x] nltcont - NLT contour
- [x] nltspect - NLT spectra
- [x] nltterms - NLT terms
- [x] nlt_timetrace - NLT time trace

### Misc diagnostics
- [x] checkpoint - Checkpoint analysis
- [x] svd_quasilinear - SVD quasilinear
- [x] svd_time - SVD time traces
- [x] srcmom1 - Source moments
- [x] tripletsummary - Triplet summary

### Supporting loop libraries (all complete)
- [x] `lib/energy_lib.py` - Energy balance loop
- [x] `lib/vsp_lib.py` - Velocity space loop
- [x] `lib/srcmom_lib.py` - Source moments loop
- [x] `lib/nlt_lib.py` - Nonlinear transfer loop
- [x] `lib/chpt_lib.py` - Checkpoint loop
- [x] `lib/triplet_lib.py` - Triplet loop
- [x] `lib/extended_lib.py` - Extended loop

## Phase 6: Polish
- [x] Session save/load (auto-save on close via closeEvent, auto-restore on launch)
- [x] Error handling (try-except in call_diags, plugin error aggregation, error summary dialog)
- [x] Progress bars (QProgressBar in OutputControls, step_progress signal from all loops)
- [x] Abort/interrupt running diagnostics (mirrors IDL click-and-hold abort):
  - `threading.Event` abort flag on `DiagState`
  - Abort checks in all time-stepping loops (mom, energy, srcmom, nlt, vsp)
  - GUI: Start button toggles to Abort while running
  - CLI: Ctrl+C (SIGINT) triggers graceful abort
  - Output stage skipped on abort
- [x] `lib/tools.py` - Fixed rm0es() floating-point precision bug; forces scientific notation for large (≥1e6) and small (<1e-4) values
- [x] `output/device.py` - Added save_multipage_ps() for actual multi-page PostScript output (mirrors IDL); save_multipage_pdf() also available
- [x] `output/device.py` - write_dat() and write_h5() now check out_format flags before writing (only write when format is enabled)
- [x] `output/device.py` - save_multipage_ps() improved: uses bbox_inches='tight' for proper page fitting, filters out None figures to avoid blank pages
- [x] `lib/data_loop.py` - Fixed ext_vars bug: set_external_vars() only called if ext_vars empty (prevents GUI values from being overwritten by defaults)
- [x] `output/device.py` - PostScript output matching IDL:
  - Added configure_ps_output() with Type 42 fonts, STIX mathtext fontset
  - Page size matches IDL: 17×25 cm (6.7×9.8 inches)
  - Figures resized to fit page before saving (no PS transforms)
  - Higher DPI (300) for print quality
- [x] `plugins/nrgsummary.py` - Figure sizes adjusted for PS page (6.5×9 inches max), table font sizes increased for readability
- [x] Multi-page PS output for all plugins with multiple figures (mirrors IDL multi-page PS):
  - [x] `plugins/nrgsummary.py` - traces, growth rates, saturation, SI tables
  - [x] `plugins/timetrace.py` - all time trace pages per species
  - [x] `plugins/fluxspectra.py` - all flux spectra pages per species
  - [x] `plugins/fluxprof.py` - all flux profile pages per species
  - [x] `plugins/spectra.py` - all kx/ky spectra per species
  - [x] `plugins/spectra_y.py` - all ky and kx spectra per species
  - [x] `plugins/fluxprof2D.py` - all 2D flux profiles per species
  - [x] `plugins/fluxgrad.py` - chi time traces and scatter plots per species
