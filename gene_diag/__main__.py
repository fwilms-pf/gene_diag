"""Entry point for python -m gene_diag."""

from __future__ import annotations

import sys


def main():
    # Check for --cli or positional path argument to dispatch to CLI mode
    if "--cli" in sys.argv or len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        from gene_diag.cli.runner import main as cli_main

        # If --cli is used, remap argv for the CLI parser
        argv = list(sys.argv[1:])
        if "--cli" in argv:
            idx = argv.index("--cli")
            argv.pop(idx)
            # The next argument after --cli is the data path
            # Move it to be the first positional argument
            if idx < len(argv):
                path = argv.pop(idx)
                argv.insert(0, path)

        sys.exit(cli_main(argv))
    else:
        from gene_diag.app import run_gui

        sys.exit(run_gui())


if __name__ == "__main__":
    main()
