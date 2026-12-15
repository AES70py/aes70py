from typing import Callable, List, Any, Optional
from aes70.types.ocaevent import OcaEvent
import logging

logger = logging.getLogger(__name__)

# Event delivery involves three layers, each with its own ``emit`` and its own
# calling convention. They are easy to confuse:
#
#   1. EventSubscription.emit(ok, notification)       (remote_device.py)
#      Device level. Called once per notification received from the device
#      with the raw, undecoded payload. Calls each registered callback as
#      ``cb(ok, notification)``. The callback is Event.callback.
#
#   2. BaseEvent.emit(results)                        (this file)
#      Controller level. Called by Event.callback / PropertyEvent.callback
#      with ONE list holding the decoded callback arguments. Do not unpack the
#      list when calling it: ``self.emit(args)``, never ``self.emit(*args)``.
#
#   3. EventSubscriber.emit(ctx, results)             (this file)
#      Per-subscriber level. Calls the user's handler as ``handler(*results)``,
#      which is where the list from layer 2 is unpacked.
#
# A third, unrelated mechanism, aes70.events.Events.emit(name, *args), is the
# generic named-event emitter used by connections and RemoteDevice ('close',
# 'error', ...). It is not part of this chain.

class EventSubscriber:
    def __init__(self, callback: Callable, failure_callback: Optional[Callable] = None):
        self.callback = callback
        self.failure_callback = failure_callback

    def emit(self, ctx: Any, results: List[Any]):
        """Call the handler as ``callback(*results)``.

        ``results`` is the list of positional arguments for the handler, so
        an event with a single struct argument must pass ``[struct]``. An
        exception raised by the handler is logged and suppressed.
        """
        try:
            self.callback(*results)
        except Exception as error:
            logger.error(f'Exception thrown by event handler: {error}')

    def emit_error(self, ctx: Any, error: Exception):
        if self.failure_callback:
            try:
                self.failure_callback(error)
            except Exception as e:
                logger.error(f'Exception thrown by error event handler: {e}')
        else:
            logger.warning(f'No handler for error: {error}')

class BaseEvent:
    """Base class for controller-side events with a list of subscribers."""

    def __init__(self, obj: Any, id: int, argument_types: List[type]):
        self.object = obj
        self.id = id
        self.subscribers: List[EventSubscriber] = []
        self.result = None
        self.argument_types = argument_types

    def has_subscribers(self) -> bool:
        return len(self.subscribers) > 0

    def emit(self, results: List[Any]):
        """Deliver one event occurrence to every subscriber.

        ``results`` is a single list of the arguments the handler will receive;
        each subscriber calls ``handler(*results)``. Pass the list itself, not
        its items: ``emit([7, 9])`` calls ``handler(7, 9)``, and
        ``emit([struct])`` calls ``handler(struct)``.
        """
        for subscriber in self.subscribers:
            subscriber.emit(self.object, results)

    def emit_error(self, error: Exception):
        """Pass ``error`` to each subscriber's failure callback, then drop all subscribers."""
        for subscriber in self.subscribers:
            subscriber.emit_error(self.object, error)
        self.subscribers.clear()

    def get_oca_event(self) -> OcaEvent:
        return OcaEvent(self.object.ObjectNumber, self.id)

    def do_subscribe(self):
        pass

    def do_unsubscribe(self):
        pass

    def _remove_subscriber(self, index: int):
        if self.subscribers:
            self.subscribers.pop(index)
            self.do_unsubscribe()

    def subscribe(self, callback: Callable, failure_callback: Optional[Callable] = None) -> Callable:
        subscriber = EventSubscriber(callback, failure_callback)
        self.subscribers.append(subscriber)

        if len(self.subscribers) == 1:
            self.do_subscribe()

        def unsubscribe():
            try:
                index = self.subscribers.index(subscriber)
                self._remove_subscriber(index)
            except ValueError:
                pass

        return unsubscribe

    def unsubscribe(self, callback: Callable) -> bool:
        for i, subscriber in enumerate(self.subscribers):
            if subscriber.callback == callback:
                self._remove_subscriber(i)
                return True
        raise Exception('Subscriber does not exist.')

    def dispose(self):
        self.subscribers.clear()
        if self.subscribers:
            try:
                self.do_unsubscribe()
            except Exception:
                pass



