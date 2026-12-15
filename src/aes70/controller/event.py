from aes70.controller.base_event import BaseEvent
from aes70.ocp1.ocapropertychangedeventdata import OcaPropertyChangedEventData
from logging import getLogger

logger = getLogger(__name__)

emptyBuffer = bytes()

class Event(BaseEvent):
    """A remote OCA event, as exposed by control classes (e.g. ``obj.OnStatusChange``).

    The notification payload is decoded using ``argumentTypes`` and handlers
    registered with ``subscribe`` receive one positional argument per declared
    type: ``handler(arg0, arg1, ...)``. An event declaring a single struct
    argument calls ``handler(struct)``.

    The one exception is ``OnPropertyChanged``, whose handlers receive
    ``(propertyId, data, changeType)``, i.e. the decoded tuple is unpacked.
    """
    def __init__(self, object, id, argumentTypes):
        super().__init__(object, id, argumentTypes)
        
        def callback(ok, notification):
            if not ok:
                self.emit_error(notification)
                return

            if not self.has_subscribers():
                return

            if hasattr(notification, 'exception') and notification.exception:
                self.emit_error(Exception(f'Notification error: {notification.exception}'))
                return

            args = [None] * len(argumentTypes)
            data = memoryview(notification.parameters if notification.parameters is not None else emptyBuffer)

            pos = 0
            for i in range(len(argumentTypes)):
                pos, tmp = argumentTypes[i].decode_from(data, pos)
                args[i] = tmp

            # BaseEvent.emit expects one collection of callback arguments;
            # EventSubscriber unpacks that collection when calling the handler.
            # Unpacking here breaks multi-argument events and makes a single
            # scalar or struct incorrectly serve as the argument collection.
            # PropertyChanged is special: its one decoded payload contains
            # the established (property_id, data, change_type) callback args.
            if len(argumentTypes) == 1 and argumentTypes[0] is OcaPropertyChangedEventData:
                self.emit(args[0])
            else:
                # Preserve a single list/struct as one callback argument.
                self.emit(args)
            
        self.callback = callback

    def do_subscribe(self):
        self.object.device.add_subscription(
            self.get_oca_event(),
            self.callback
        )

    def do_unsubscribe(self):
        self.object.device.remove_subscription(
            self.get_oca_event(),
            self.callback
        )
