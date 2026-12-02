# Doorkeeper — Installation

Back to the [README](../README.md).

## Installation

### Requirements

| Requirement | Recommendation |
| --- | --- |
| Python | **3.10 or newer, 3.12 recommended** (developed and tested on Python 3.12.3). 3.9 and below will not work — the code uses `X \| None` type syntax and `Path.is_relative_to`, both 3.10+. |
| Dependencies | **None.** Standard library only — no runtime dependencies, no lockfile, no virtualenv required. You still install the package itself with `pip install doorkeeper` (see below). |
| OS | Anywhere Python 3.10+ runs — macOS, Linux, Windows (WSL recommended on Windows for the shell examples). |
| Docker (optional) | Only if you want the container route below. Docker 20.10+ and Compose v2 are enough; the image is `python:3.12-slim`. |

Check your version first — this is the most common setup failure:

```sh
python3 --version
# want: Python 3.10.0 or newer, ideally Python 3.12.x
```

If you see 3.9 or older, install a newer Python (from
[python.org](https://www.python.org/downloads/) or your package
manager, e.g. `brew install python@3.12`) and re-run the check.
Do not try to backport the code to 3.9 — it is not worth it for a
stdlib-only project.

### Install from PyPI (recommended)

```sh
pip install doorkeeper
```

Doorkeeper is published on PyPI at
[https://pypi.org/project/doorkeeper/](https://pypi.org/project/doorkeeper/).
It requires Python 3.10 or newer (3.12 recommended); Python 3.9
will not work, and pip will refuse to install it on 3.9.

### Get the code

```sh
git clone https://github.com/juan-s001/Doorkeeper.git doorkeeper
cd doorkeeper
```

No repository URL is baked into the code, so clone from wherever
you pushed it. There is nothing else to download.

### Option 1: No install at all (recommended for trying it)

Because there are no dependencies, "installing" is just running it
from the project folder:

```sh
python3 -m doorkeeper.server
# or, with the convenience script:
./run.sh
```

That is the whole install. If you want an isolated environment
anyway (good hygiene, not required), the usual pattern works:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m doorkeeper.server
```

### Option 2: Install as a package (for using it as a library)

```sh
pip install doorkeeper
# or, from a clone, editable mode for development:
pip install -e .
```

`pip install doorkeeper` installs the package from PyPI
([https://pypi.org/project/doorkeeper/](https://pypi.org/project/doorkeeper/)),
so you can `from doorkeeper.guard import Guard` from any script on
that machine. `pip install -e .` does the same in editable mode from
a clone, so edits to the project folder are picked up immediately.
There are still no runtime dependencies to resolve — the install is
just registering the package.

Verify the install either way:

```sh
python3 -c "from doorkeeper.guard import Guard; print(Guard().handle('key-research-123', 'read_file', {'path': 'data/report.txt'}).decision)"
# ALLOW
```

### Option 3: Docker (no Python on your host needed)

```sh
docker build -t doorkeeper .
docker run -p 8080:8080 doorkeeper
```

See [Deploy it locally](usage.md#deploy-it-locally--pick-one) for the
Compose variant and the `ADMIN_KEY` warning that applies to any
published port.

### Troubleshooting install

- **`python3: command not found`** — Python is not on your PATH.
  On macOS, `brew install python@3.12`; on Ubuntu/Debian,
  `sudo apt install python3.12`.
- **`ModuleNotFoundError: No module named 'doorkeeper'`** —
  you are not in the project folder, or you ran it from a
  different directory. `cd` into the folder containing
  `doorkeeper/` and `run.sh`, then retry.
- **Port 8080 already in use** — start on another port:
  `PORT=9000 python3 -m doorkeeper.server`, then use
  `http://127.0.0.1:9000`.
- **Docker build fails on an old Docker** — the Dockerfile uses
  `python:3.12-slim` and plain `COPY`; no BuildKit features are
  required, but Docker 20.10+ is the safe floor.

