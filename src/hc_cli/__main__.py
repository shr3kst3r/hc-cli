from hc_cli.cli import run

if __name__ == "__main__":
    # run(), not app(): it is the only place HcCliError gets rendered, so
    # `python -m hc_cli` must behave exactly like the `hc` console script.
    run()
