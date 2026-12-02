#! python3
# generate_lcd_ui.py
# Script to generate and display an SVG file which 
# exposes the IP address, Mustang amplifier connectivity state
# and current selected preset to the user.

import sys
import json
import logging
import os
import signal
import subprocess
import time
import traceback
import webbrowser

from watchdog.observers import Observer
from watchdog.events import PatternMatchingEventHandler, DirCreatedEvent, FileClosedEvent
from watchdog.events import DirAttribEvent
from watchdog.utils.event_debouncer import EventDebouncer

session_startup_time = time.time()

logger = logging.getLogger("manage_console_display.py")
logging.basicConfig(level=logging.INFO)

class SessionWatcher(PatternMatchingEventHandler):

    def __init__(self, run_dir, session_startup_time, console_image_generator):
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
            

class ConsoleImageGenerator:

    def __init__(self):
        pass

    @staticmethod 
    def generate_console_image(event_list):
        print("GPI")
        pass

    
if __name__ == "__main__":
    try:
        run_dir, display_method = None, None

        # argument handling
        try:
            run_dir=sys.argv[1]
            display_method=sys.argv[2]
            if display_method=="--fbX":
                if os.path.exists("/dev/fb1"):
                    display_method="--fb1"
                elif os.path.exists("/dev/fb0"):
                    display_method="--fb0"
                else:
                    pass
            sys.argv.pop(1)
        except IndexError:
            # It's OK not to have a display_method
            assert display_method is None
            if run_dir is None:
                # defaults to current directory
                run_dir="."

        cig = ConsoleImageGenerator()
        msw = SessionWatcher(run_dir, time.time(), cig)
        observer = Observer()
        observer.schedule(msw,run_dir,recursive=True)

        with observer:
            while True:
                time.sleep(2.0)

    except Exception:
        traceback.print_exc()

