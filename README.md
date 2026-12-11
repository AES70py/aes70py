AES70py Project
==========

Pure Python 3 controller implementation of the AES70 standard.

Current features
==============

1. 100 control classes supported
2. Near complete coverage of Open Specification of AES70 2024
3. Asynchronous communication
4. TCP and WebSocket protocol connection support
5. Basic subscription support

More features are in development, so stay tuned for updates by joining our LinkedIn group:

https://www.linkedin.com/groups/9859354/

Installation
============

AES70py is a pure python library that has 2 external dependencies: promise and mdns-sd. To install it just use `pip`...

## Run Utility

Requires Python 3.12 or newer and virtual environment support (on Ubuntu, install
`python3-venv`). Installing from GitHub also requires Git.

Tip: If you are on Windows Git-bash, the default cp1252 encoding can catch scripts with unicode, use `PYTHONIOENCODING=utf-8 ./run.sh` or remove the unicode.

In the `examples/tools` folder `run.sh` is a helper bash script for quickly testing python scripts. Use `run.sh` inside a new folder alongside the desired python example(s) scripts for installing the environment and running the python.

1. Make a new directory `mkdir`, then copy the python script and `run.sh` into that new directory, (myproject).
2. You may need to `chmod +x` on run.sh
3. Run the setup project:
```
cd myproject/
./run.sh --help
./run.sh --install --script-name <script_name>.py
./run.sh --status
./run.sh --list
./run.sh
```
4. It is possible to have multiple scripts, but for now it is a helper for fast tracking the manual instructions below.

The runner installs AES70py from PyPI by default, so `--source` is optional.
When no source is supplied and PyPI is active, installing, updating, or running
a script prints `Using PyPI (default library source).` You can also explicitly
choose PyPI or install directly from the
[GitHub repository](https://github.com/AES70py/aes70py):

```sh
# Published PyPI release (also the default when no source has been saved)
./run.sh --install --script-name connect_toggle_mute.py

# Explicitly select PyPI, for example after previously selecting GitHub
./run.sh --install --script-name connect_toggle_mute.py --source pypi

# GitHub main branch
./run.sh --install --script-name connect_toggle_mute.py --source github

# A specific GitHub branch, tag, or commit; replace REF with the desired value
./run.sh --install --script-name connect_toggle_mute.py --source github --ref REF
```

The source and GitHub ref are saved in `project.conf` alongside the registered
scripts. All scripts in the folder share the same private `venv` and library
selection. Existing configurations without a source continue to default to PyPI.
GitHub defaults to `main` when first selected; subsequent commands reuse the saved
ref unless you supply another `--ref`. The `--ref` option only applies to GitHub.

Running a script never fetches updates. Registering another script keeps the
installed library unless you change the source/ref or add `--update-deps`.
To update or switch an existing environment:

```sh
# Update pip and AES70py using the saved source and ref
./run.sh --update-deps

# Switch to GitHub main, or back to the published PyPI release
./run.sh --update-deps --source github --ref main
./run.sh --update-deps --source pypi

# Register a script and update the library in one step
./run.sh --install --script-name connect_toggle_mute.py --update-deps
```

GitHub updates fetch the selected ref even when AES70py's package version has not
changed. Source/ref changes replace the installed library even if the version
matches. These operations force a reinstall, which can also reinstall dependencies.
New settings are saved only after installation succeeds; a failed installation
does not change the saved selection or fall back to another source.

Use `./run.sh --status` to see the saved source/ref, installed version, installation
origin, and GitHub commit when available. Both sources use pip to install AES70py
and its dependencies into the private environment; no manual activation is needed.

## Manual Steps for testing examples
In your terminal use the following (this sets up a virtual environment to keep all of the python libraries 
in a private location):

```
python3 -m venv aes70-project
```
```
cd aes70-project
```
```
source bin/activate
```
```
python3 -m pip install aes70py
```

Copy an example, such as  examples/connect_toggle_mute.py from our github repository (https://github.com/AES70py/aes70py)
 to the aes70-project directory.

Modify it to suit your device ip address and port. 

Then run:

```
python3 connect_toggle_mute.py
```

## Testing

From the repository root, run `make test` for the local pytest suite. The
target installs the project and its test dependencies in `testvenv`. The live
tests are skipped by default.

### Live integration tests

Run the full suite with live integration tests enabled:

```sh
make test LIVE=1
```

This enables pytest's `-s` option so you can see the object roles and values as
the tests run. To run only the live tests in an environment with the project's
`dev` dependencies installed:

```sh
python3 -m pytest -s tests/test_live_devices.py --aes70-live
```

The tests connect to `usa.aes70x.net` on TCP ports `65000`–`65003` in order.
For each device, they print the reported `OcaVersion` and the OCP.1 notification
PDUs actually received: `Notification` (type 2), `Notification2` (type 5), or both.
They walk each device's object tree, print sensor readings and actuator values,
then subscribe to one property per writable actuator, change it, and verify
that both the notification and the readback contain the new value. On each
device, one actuator is changed five times without waiting for individual
notifications. All five updates must arrive in order within one second of the
final write acknowledgement. The tests restore and verify the original
settings. Container blocks and read-only sensors are reported without writes.
The tests also skip writes when an actuator's original value falls outside its
advertised range and may not be restorable.

Post any and all requests to the issues, many thanks.

The AES70py Team
