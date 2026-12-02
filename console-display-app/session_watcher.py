#! python3
# session_watcher.py

# Defines class SessionWatcher which monitors the runtime
# filesystem under the maneline app, identifies new session
# directories as and when they are created, and triggers
# console display updates to reflect the amp-details.json 
# and preset-details.json files generated within the 
# session directory.

import logging
import os

from watchdog.events import PatternMatchingEventHandler, DirCreatedEvent, FileClosedEvent
from watchdog.utils.event_debouncer import EventDebouncer

logger = logging.getLogger("session_watcher")
logging.basicConfig(level=logging.INFO)

class SessionWatcher(PatternMatchingEventHandler):

    def __init__(self, run_dir):
        PatternMatchingEventHandler.__init__(
            self,
            patterns=[ 
                ".",
                "./session_*", 
                "./**/amp-details.json",
                "./**/preset-details.json",
            ],
            ignore_directories=False,
        )
        self.run_dir = run_dir
        self.session_startup_time = session_startup_time
        self.console_image_generator = console_image_generator
        self.session_dir = None
        self.amp_details_mtime = None
        self.amp_details_json = None
        self.preset_details_mtime = None
        self.preset_details_json = None
        self.debouncer = EventDebouncer(
            debounce_interval=2.0, events_callback = ConsoleImageGenerator.generate_console_image
        )
        self.logging_file_handler = None

    def on_any_event(self, event):
        if isinstance(event,DirCreatedEvent):
            logging.info(f"New session directory created at {event.src_path}")
            if self.logging_file_handler is not None:
                logger.removeHandler(self.logging_file_handler)
                self.logging_file_handler.close()
            self.session_dir = event.src_path
            self.logging_file_handler = logging.FileHandler(os.path.join(
                self.session_dir, "manage_console_display.log"
            ))
            logger.addHandler(self.logging_file_handler)
        elif event.src_path.endswith(".json") is False:
            pass
        elif event.event_type in ( "opened", "modified", "closed_no_write"):
            pass
        elif isinstance(event,FileClosedEvent):
            logger.info(event)
            self.debouncer.handle_event(event)
        else:
            logger.info(event)
