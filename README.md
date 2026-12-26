# DARWIN

Can a small neural network discover how to move a two-legged robot using only feedback from a physics simulation?

The first milestone builds a repeatable 2D world and a controller with 134 parameters. See [the lab notebook](docs/guide.md) for the reasoning behind the design.

Run with Python 3.14 from the repository root.

```sh
python -m venv .venv
# Windows PowerShell
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pytest
```
