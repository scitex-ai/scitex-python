---
description: |
  [TOPIC] Quick start — scitex umbrella
  [DETAILS] A complete synthetic signal example using scitex.plt and scitex.io with an explicit absolute output path. Advanced session/provenance behavior belongs to its owning package.
tags: [scitex-quick-start]
---

# Quick start — scitex

After installation, run this in your project directory:

```python
from pathlib import Path

import numpy as np
import scitex

x = np.linspace(0, 2 * np.pi, 200)
y = np.sin(x)

fig, ax = scitex.plt.subplots()
ax.plot(x, y)
ax.set_xyt("Time", "Amplitude", "Synthetic signal")

output = Path("outputs/signal.png").resolve()
scitex.io.save(fig, str(output))
```

It writes `outputs/signal.png` and a FigRecipe recipe beside it. The data is
synthetic. Font rendering depends on the environment; the example does not
assert a pixel-identical style across platforms.

The same Python example is presented in the repository README. Its generated
PNG and recipe were checked in separate normal public-release and source-wheel
environments. Consult figrecipe and scitex-io for format/plugin details, and
scitex-session/scitex-clew for session injection and provenance configuration.

## In a research project

Analysis parameters live in `config/*.yaml`, not in `main()` defaults or
the CLI. The file stem is the namespace and keys are upper-cased:

```yaml
# config/ANALYSIS.yaml
N_POINTS: 100
X_MAX: 10
```

```python
import scitex
import numpy as np

@scitex.session
def main(
    CONFIG=scitex.INJECTED,              # ./config/*.yaml
    plt=scitex.INJECTED,                 # pre-styled matplotlib
    logger=scitex.INJECTED,
):
    """Quick-start demo. Docstring becomes --help text."""
    x = np.linspace(0, CONFIG.ANALYSIS.X_MAX, CONFIG.ANALYSIS.N_POINTS)
    y = np.sin(x)

    fig, ax = plt.subplots()
    ax.plot_line(x, y)                   # data tracked for CSV export
    ax.set_xyt("X", "sin(X)", "demo")

    scitex.io.save(fig, "sine.png")      # writes sine.png + sine.csv
    scitex.io.save({"x": x, "y": y}, "data.pkl")
    logger.info("done")
    return 0


if __name__ == "__main__":
    main()
```

Run it:

```bash
python script.py        # run from the directory that holds config/
# Outputs land in ./script_out/FINISHED_SUCCESS/<session_id>/
```

`./config/` is resolved against the working directory. Keep `main()`
arguments for non-numeric inputs (`data_path: str = "data.csv"`,
subject ids). There is no CLI override for `CONFIG` values; edit the YAML.
Each run freezes the values it used in `CONFIGS/CONFIG.yaml`. In
`project-type: research` projects, `scitex-dev` >= 0.64.0 rule STX-S008
warns on numeric `main()` defaults and other hard-coded parameters.
