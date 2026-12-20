# picogame-stubs

Type stubs (`.pyi`) for the **native `picogame` and `picogame3d` modules** of CircuitPython 11. They give
VS Code (Pylance), Pyright and mypy autocomplete and type checking for `import picogame as pg` while you
edit a game on your PC.

    pip install "git+https://github.com/MakerClassCZ/picogame-libs#subdirectory=stubs"
    # (or the picogame_stubs-*.whl attached to each release)

`pip install "circuitpython-stubs>=11"` already contains the same two stubs, together with `board`,
`displayio`, `synthio` and the rest. Install one package or the other: they write to the same folders.

The `picogame_*` helper libraries are plain Python: point Pylance at a checkout of this repo
(`python.analysis.extraPaths`), not at the board's `/lib` (`.mpy` bytecode can't be analysed).

The stubs are generated from the engine's `//|` docstrings (`tools/extract_pyi.py` from CircuitPython).
Regenerate them from a release tag, so that only what has shipped appears here:

    stubs/regen.sh /path/to/circuitpython 11.0.0
