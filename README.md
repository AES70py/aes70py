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

Dependency: package `python3-venv`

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
