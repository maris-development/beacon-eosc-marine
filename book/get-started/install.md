# Install

## What you need

- Python 3.10 or later.
- An access token for the EOSC-Marine Beacon instance.

## Install the package

1. Make a virtual environment.

   ```bash
   python -m venv .venv
   ```

2. Start the virtual environment.

   On Linux and macOS:

   ```bash
   source .venv/bin/activate
   ```

   On Windows:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install the packages.

   ```bash
   pip install "beacon-api>=1.3.4" pandas pyarrow
   ```

## Set the access token

The examples in this book read the token from the environment variable `BEACON_TOKEN`.
Do not write the token in a notebook or in a script.

On Linux and macOS:

```bash
export BEACON_TOKEN="<your token>"
```

On Windows:

```powershell
$env:BEACON_TOKEN = "<your token>"
```

The variable is valid for the current terminal only.
Start Python or Jupyter from the same terminal.
