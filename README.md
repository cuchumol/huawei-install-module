# huawei-install-module

Installation of a module on Huawei devices over SSH and FTP.
For every device the script creates a temporary FTP user, uploads the module, installs it, optionally sets it for next startup, and removes the FTP user.


## Installation

python3.14  

With Poetry:

```bash
poetry install
poetry run python module_install.py
```

With pip:

```bash
python -m venv .venv
source .venv/bin/activate     
pip install -r requirements.txt
python module_install.py
```


## Usage

```bash
python module_install.py
```

The script asks for:

1. SSH username and password (the password is not echoed)
2. Path to the YAML device file 
3. Confirmation (`y`) before starting



## Output

- `logs/run.log` — progress of the script itself
- `logs/<hostname>.txt` — raw SSH session of each device
- `result_tables/install_<timestamp>.xlsx` — summary table

