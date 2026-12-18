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
import shutil
import sys

from watchdog.events import PatternMatchingEventHandler
from watchdog.events import DirCreatedEvent, DirDeletedEvent, DirAttribEvent, DirModifiedEvent
from watchdog.events import FileOpenedEvent, FileClosedNoWriteEvent, FileModifiedEvent, FileClosedEvent
from watchdog.utils.event_debouncer import EventDebouncer

import update_console_image

_CDA_BEFORE_SESSION_LOGFILE = "console-display-app_before_session.log"

# The logger is initialized in manage_console_display.py before this is imported
logger = logging.getLogger("console-display-app")

class SessionWatcher(PatternMatchingEventHandler):

    def __init__(self, run_dir):
        PatternMatchingEventHandler.__init__(
            self,
            patterns=[ 
                "session_*", 
                "preset-details.json",
                "amp-details.json",
            ],
            ignore_patterns=[
                "session_*.zip",
                "*.log",
            ],
            ignore_directories=False,
        )
        self.run_dir = os.path.realpath(run_dir)
        self.session_dir = None
        self.amp_details_mtime = None
        self.amp_details_json = None
        self.preset_details_mtime = None
        self.preset_details_json = None
        self.debouncer = EventDebouncer(
            debounce_interval=0.2, 
            events_callback = update_console_image.update_console_image
        )
        self.logging_file_handler = logging.FileHandler(os.path.join(
            self.run_dir, _CDA_BEFORE_SESSION_LOGFILE
        ))
        self.logging_file_handler.setLevel(logging.INFO)
        logger.addHandler(self.logging_file_handler)

    def on_created(self, event):
        try:
            if isinstance(event,DirCreatedEvent):
                logger.removeHandler(self.logging_file_handler)
                self.logging_file_handler.close()
                self.session_dir = event.src_path
                self.logging_file_handler = logging.FileHandler(os.path.join(
                    self.session_dir, "console-display-app.log"
                ))
                logger.setLevel(logging.INFO)
                self.logging_file_handler.setLevel(logging.INFO)
                self.logging_file_handler.setFormatter(logging.Formatter(
                    style="{", fmt="{relativeCreated:9.1f} {levelname:10s} {filename:25s} {lineno:4d} {msg}"
                ))
                logger.addHandler(self.logging_file_handler)
                before_session_log_path = os.path.join(
                    self.run_dir, 
                    "console-display-app.log"
                )
                if os.path.exists(before_session_log_path):
                    shutil.move(
                        before_session_log_path,
                        os.path.join(self.session_dir, "console-display-app_before-session.log")
                    )
                logging.info(f"New session directory created at {event.src_path}")
        except:
            logger.error(sys.exc_info())
        self.logging_file_handler.flush()

    def on_any_event(self, event):
        try:
            if (
                (event.src_path.endswith(".json")) and 
                isinstance(event,(FileClosedEvent,))
            ):
                logger.info(f"JSON file closed: {event}")
                self.debouncer.handle_event(event)
            elif isinstance(event, DirCreatedEvent):
                self.on_created(event)         
            elif isinstance(event, (
                DirCreatedEvent, DirDeletedEvent, DirAttribEvent, DirModifiedEvent,
                FileOpenedEvent, FileModifiedEvent, FileClosedNoWriteEvent,
            )):
                return         
            else:
                logger.info(f"Something else: {event}")
        except:
            logger.error(sys.exc_info())
        self.logging_file_handler.flush()
