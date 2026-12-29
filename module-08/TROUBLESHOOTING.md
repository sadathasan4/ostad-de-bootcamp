# When `pip install` fails

## "Unknown compiler(s)" / "Preparing metadata (pyproject.toml) did not run successfully"

```
ERROR: Unknown compiler(s): [['cc'], ['gcc'], ['clang'], ...]
Running `gcc --version` gave "[Errno 2] No such file or directory: 'gcc'"
```

**What it means.** pip could not find a prebuilt wheel of that package
for your Python version, so it fell back to building it from source.
Building pandas from source needs a C compiler. You do not have one,
and you do not need one.

**Check your Python version:**

```bash
python -V
```

A pinned `pandas==2.2.3` has wheels for Python 3.9 – 3.12 only. On
3.13 or newer, pip has nothing to download and tries to compile.

**The fix — seconds, no sudo:**

```bash
pip install requests pandas pyarrow
```

Unpinned, pip picks a version that ships a wheel for your Python.

**Do not** `sudo apt install build-essential` to force the old version
unless you genuinely need that exact one. Compiling pandas takes
several minutes and solves a problem you do not have.

---

## Why the requirements file uses `>=` and not `==`

Module 6 pinned exact versions, and that was the right lesson there:
pinning is how you make a build reproducible.

This is the other half of that lesson. A pin is a promise that the
exact version will be *available*. When the pinned version has no wheel
for your interpreter, the pin stops being reproducibility and becomes a
compiler dependency you never asked for.

Pin exact versions in a deployed service where you control the Python
version. Use floors in teaching material and libraries, where you do
not.

---

## Other things that go wrong

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'requests'` | Your venv is not active. `source .venv/bin/activate` — look for `(.venv)` in your prompt. |
| `externally-managed-environment` | You are outside the venv. Activate it. Do not reach for `--break-system-packages`. |
| `pip` is slow or times out | `pip install --timeout 60 requests pandas pyarrow` |
| `ImportError: ... pyarrow` on `to_parquet` | `pip install pyarrow` |
| SSL / certificate errors | Usually a corporate network. Try a different connection before you debug it. |
| Everything installs but `ingest.py` says the API is unreachable | `--offline`. The lab is built to work without the network. |
