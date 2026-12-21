"""Native OEM Fn events. Never consumes events or records other keyboard input."""
from PySide6.QtCore import QObject,Signal

class FnListener(QObject):
    pressed=Signal()
    def __init__(self,parent=None):
        super().__init__(parent);self.queue=None;self.controller=None;self.token=None;self.error='';self.events=0;self.operation=None
    def start(self):
        try:
            from winrt.windows.system import DispatcherQueueController
            from winrt.windows.ui.input import SystemButtonEventController
            self.queue=DispatcherQueueController.create_on_dedicated_thread()
            self.controller=SystemButtonEventController.create_for_dispatcher_queue(self.queue.dispatcher_queue)
            def pressed(sender,args):
                self.events+=1
                self.pressed.emit()
                # Do not set Handled: retain OEM keyboard behavior.
            self.handler=pressed
            self.token=self.controller.add_system_function_button_pressed(self.handler)
            return True
        except Exception as exc:
            self.error=str(exc);self.stop();return False
    def stop(self):
        # Close the controller first, then shut down its dispatcher queue.
        if self.controller:
            if self.token is not None:self.controller.remove_system_function_button_pressed(self.token)
            self.controller.close();self.controller=None;self.token=None
        if self.queue:
            self.operation=self.queue.shutdown_queue_async();self.queue=None
