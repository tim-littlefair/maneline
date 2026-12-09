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

from watchdog.events import PatternMatchingEventHandler
from watchdog.events import DirCreatedEvent, DirAttribEvent, FileModifiedEvent, FileClosedEvent
from watchdog.utils.event_debouncer import EventDebouncer

import update_console_image

# The logger is initialized in manage_console_display.py before this is imported
logger = logging.getLogger("console-display-app")

class SessionWatcher(PatternMatchingEventHandler):

    def __init__(self, run_dir):
        PatternMatchingEventHandler.__init__(
            self,
            patterns=[ 
                ".",
                "session_*", 
                "amp-details.json",
                "preset-details.json",
            ],
            ignore_directories=False,
        )
        self.run_dir = run_dir
        self.session_dir = None
        self.amp_details_mtime = None
        self.amp_details_json = None
        self.preset_details_mtime = None
        self.preset_details_json = None
        self.debouncer = EventDebouncer(
            debounce_interval=0.2, 
            events_callback = update_console_image.update_console_image
        )
        self.logging_file_handler = None

    def on_created(self, event):
        if isinstance(event,DirCreatedEvent):
            if self.logging_file_handler is not None:
                logger.removeHandler(self.logging_file_handler)
                self.logging_file_handler.close()
            self.session_dir = event.src_path
            self.logging_file_handler = logging.FileHandler(os.path.join(
                self.session_dir, "console-display-app.log"
            ))
            logger.addHandler(self.logging_file_handler)
            logging.info(f"New session directory created at {event.src_path}")

    def on_any_event(self, event):
        if (
            (event.src_path.endswith(".json")) and 
            isinstance(event,(FileClosedEvent,FileModifiedEvent))
        ):
            logger.info(f"JSON file modified or closed: {event}")
            self.debouncer.handle_event(event)
        elif isinstance(event, DirCreatedEvent):
            self.on_created(event)         
        elif isinstance(event, DirAttribEvent):
            return         
        else:
            logger.info(f"Something else: {event}")
