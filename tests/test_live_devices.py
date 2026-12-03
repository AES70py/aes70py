"""TCP read/write and subscription tests for the public OCA Virtual Device Network."""

import asyncio
import socket
import time

import pytest

from aes70.controller.arguments import Arguments
from aes70.controller.control_classes.ocablock import OcaBlock
from aes70.controller.remote_device import RemoteDevice, eventToKey
from aes70.controller.tcp_connection import TCPConnection
from aes70.ocp1.notification import Notification
from aes70.ocp1.notification2 import Notification2
from aes70.types.ocaimpedance import OcaImpedance
from aes70.types.ocapropertychangetype import OcaPropertyChangeType


HOST = 'usa.aes70x.net'
PORTS = range(65000, 65004)
COMMAND_TIMEOUT = 5
NOTIFICATION_TIMEOUT = 1.0

# One representative value per actuator. Basic actuators and sensors use
# Setting and Reading respectively, including their generated method aliases.
VALUE_PROPERTIES = {
    'OcaMute': 'State',
    'OcaPolarity': 'State',
    'OcaSwitch': 'Position',
    'OcaGain': 'Gain',
    'OcaPanBalance': 'Position',
    'OcaDelay': 'DelayTime',
    'OcaFrequencyActuator': 'Frequency',
    'OcaFilterClassical': 'Frequency',
    'OcaFilterParametric': 'Frequency',
    'OcaFilterFIR': 'Coefficients',
    'OcaDynamics': 'AttackTime',
    'OcaDynamicsDetector': 'AttackTime',
    'OcaSignalGenerator': 'Frequency1',
    'OcaTemperatureActuator': 'Temperature',
    'OcaIdentificationActuator': 'Active',
}


class ObservedTCPConnection(TCPConnection):
    """Record which notification PDUs the live session actually decodes."""

    def __init__(self, sock):
        self.notification_types = set()
        super().__init__(sock, {})

    def incoming(self, pdus):
        for pdu in pdus:
            if isinstance(pdu, (Notification, Notification2)):
                self.notification_types.add(type(pdu))
        super().incoming(pdus)


async def with_timeout(awaitable, timeout=COMMAND_TIMEOUT):
    # Let the connection settle an outstanding command on reply or close.
    # Cancelling the wrapped Future can race with the receive thread.
    task = asyncio.ensure_future(awaitable)
    try:
        return await asyncio.wait_for(asyncio.shield(task), timeout)
    except TimeoutError:
        task.add_done_callback(lambda done: done.exception() if not done.cancelled() else None)
        raise


def walk_tree(nodes, depth=0):
    for node in nodes:
        if isinstance(node, list):
            yield from walk_tree(node, depth + 1)
        else:
            yield depth, node


def current_value(result):
    # Bounded getters return (value, minimum, maximum), while list-valued
    # properties return a plain list that must be kept intact.
    return result.item(0) if isinstance(result, Arguments) else result


def display(value):
    if getattr(value, 'isEnum', False):
        return value.name or str(value.value)
    if isinstance(value, OcaImpedance):
        return repr(vars(value))
    return repr(value)


def changed_value(result):
    original = current_value(result)
    if isinstance(result, Arguments):
        _, minimum, maximum = result.values
        # Use exactly representable numbers when possible, including for
        # Float32; a bound came from the device and is already representable.
        for candidate in (0, 1, -1, minimum, maximum):
            if minimum <= candidate <= maximum and candidate != original:
                return candidate
    elif isinstance(original, bool):
        return not original
    elif isinstance(original, str):
        return 'B' if original == 'A' else 'A'
    elif getattr(original, 'isEnum', False):
        return next(type(original)(value) for value in original.values().values()
                    if value != original.value)
    elif isinstance(original, list) and original:
        # Keep the bit count or the FIR filter length unchanged.
        first = original[0]
        replacement = not first if isinstance(first, bool) else (0.0 if first else 1.0)
        return [replacement, *original[1:]]
    raise ValueError(f'No distinct test value for {result!r}')


async def wait_for_subscription(obj, queue):
    # subscribe() returns before the remote Subscribe command is acknowledged.
    key = eventToKey(obj.OnPropertyChanged.get_oca_event())
    subscription = obj.device.subscriptions[key]
    await with_timeout(subscription.subscribing)
    if not subscription.version:
        raise await asyncio.wait_for(queue.get(), COMMAND_TIMEOUT)


async def verify_notifications(queue, expected, started, last_write, description):
    deadline = last_write + NOTIFICATION_TIMEOUT
    for index, target in enumerate(expected, start=1):
        while True:
            try:
                event = queue.get_nowait()
            except asyncio.QueueEmpty:
                remaining = deadline - time.monotonic()
                try:
                    event = await asyncio.wait_for(queue.get(), remaining)
                except TimeoutError:
                    raise AssertionError(
                        f'received {index - 1}/{len(expected)} notifications within '
                        f'{NOTIFICATION_TIMEOUT:g}s of the last write; next expected {display(target)}'
                    ) from None
            if isinstance(event, Exception):
                raise event
            received_at, value = event
            if received_at >= started:
                break
        assert received_at <= deadline, f'notification {index} arrived after the deadline'
        assert value == target, f'notification {index}: expected {display(target)}, got {display(value)}'
    elapsed = max(0.0, received_at - last_write)
    print(f'{description}: received {len(expected)} notification(s) in order '
          f'({elapsed:.3f}s after the final write acknowledgement)')


async def check_object(obj, description, burst=False):
    if isinstance(obj, OcaBlock):
        print(f'{description}: container (no scalar value)')
        return False

    name = VALUE_PROPERTIES.get(obj.ClassName, 'Reading' if hasattr(obj, 'GetReading') else 'Setting')
    getter = getattr(obj, f'Get{name}')
    result = await with_timeout(getter())
    original = current_value(result)
    print(f'{description}: {name} = {display(original)}')
    assert original is not None, f'{name} returned no value'
    if name == 'Reading':
        print(f'{description}: read-only')
        return False

    if isinstance(result, Arguments):
        _, minimum, maximum = result.values
        if not minimum <= original <= maximum:
            print(f'{description}: write skipped; original value is outside '
                  f'the reported range [{minimum}, {maximum}] and may not be restorable')
            return False

    setter = getattr(obj, f'Set{name}')
    target = changed_value(result)
    assert target != original
    updates = [target, original, target, original, target] if burst else [target]
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    def on_change(value, change_type, _property_id):
        if change_type == OcaPropertyChangeType.CurrentChanged:
            loop.call_soon_threadsafe(queue.put_nowait, (time.monotonic(), value))

    def on_error(error):
        loop.call_soon_threadsafe(queue.put_nowait, error)

    # Subscriptions are scoped to the device's TCP session and close with it.
    getattr(obj, f'On{name}Changed').subscribe(on_change, on_error)
    await wait_for_subscription(obj, queue)
    started = time.monotonic()
    try:
        for value in updates:
            await with_timeout(setter(value))
        last_write = time.monotonic()
        await verify_notifications(queue, updates, started, last_write, description)
        actual = current_value(await with_timeout(getter()))
        print(f'{description}: {name} after Set = {display(actual)}')
        assert actual == updates[-1], f'expected {display(updates[-1])}, got {display(actual)}'
    finally:
        # Restore even when a write timed out or a notification was lost.
        await with_timeout(setter(original))
        restored = current_value(await with_timeout(getter()))
        assert restored == original, f'expected to restore {display(original)}, got {display(restored)}'
    return True


async def check_device(port):
    endpoint = f'{HOST}:{port}'
    print(f'\n{endpoint}')
    with socket.create_connection((HOST, port), timeout=COMMAND_TIMEOUT) as sock:
        connection = ObservedTCPConnection(sock)
        try:
            device = RemoteDevice(connection)
            version = await with_timeout(device.DeviceManager.GetOcaVersion())
            print(f'{endpoint}: reported OcaVersion = {version}')
            tree = await with_timeout(device.get_device_tree(), timeout=20)
            assert tree, f'{endpoint}: empty object tree'

            failures = []
            writes = 0
            for depth, obj in walk_tree([device.Root, tree]):
                description = f'{"  " * depth}{obj.ClassName} #{obj.ono}'
                try:
                    role = await with_timeout(obj.GetRole())
                    assert isinstance(role, str), f'GetRole returned {role!r}'
                    description += f' Role={role!r}'
                    writes += await check_object(obj, description, burst=(writes == 0))
                except Exception as error:
                    print(f'{description}: {type(error).__name__}: {error}')
                    error.add_note(f'{endpoint}: {description.strip()}')
                    failures.append(error)
                    if connection.is_closed():
                        break

            notification_types = sorted(connection.notification_types.copy(), key=lambda pdu: pdu.message_type)
            observed = ', '.join(f'{pdu.__name__} (type {pdu.message_type})' for pdu in notification_types)
            print(f'{endpoint}: OCP.1 notification PDUs observed: {observed or "none"}')
            if failures:
                raise ExceptionGroup(f'{endpoint}: object checks failed', failures)
            assert writes, f'{endpoint}: no successful write/readback checks'
            assert notification_types, f'{endpoint}: no notification PDUs observed'
            print(f'{endpoint}: verified and restored {writes} writable objects')
        finally:
            connection.close()
            # Allow the loop to deliver pending command failures on close.
            await asyncio.sleep(0)


@pytest.mark.parametrize('port', PORTS)
def test_live_device(request, port):
    if not request.config.getoption('--aes70-live'):
        pytest.skip('requires --aes70-live (writes to public demo devices)')
    asyncio.run(check_device(port))
