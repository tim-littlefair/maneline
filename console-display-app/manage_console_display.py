#! python3
# generate_lcd_ui.py
# Script to generate and display an SVG file which 
# exposes the IP address, Mustang amplifier connectivity state
# and current selected preset to the user.

import sys
import logging
import os
import time
import traceback

from watchdog.observers import Observer

# Initialize the logger before importing other packages which log
logger = logging.getLogger("console-display-app")
logging.basicConfig(level=logging.INFO)

import session_watcher
import update_console_image


# Get local ip address
# ref: https://stackoverflow.com/a/23822431
def getNetworkIp():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.connect(('<broadcast>', 12345))  # 12345 is random port. 0 fails on Mac.
    return s.getsockname()[0]
  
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
            sys.argv.pop(2)
        except IndexError:
            # It's OK not to have a display_method
            assert display_method is None
            if run_dir is None:
                # defaults to current directory
                run_dir="."

        msw = session_watcher.SessionWatcher(run_dir)

        # We can't initialize the package which updates
        # the SVG until we have a session directory
        observer1 = Observer()
        observer1.schedule(msw,run_dir,recursive=True)
        observer1.start()
        while msw.session_dir is None:
            # Can't log until session directory is up
            print("Waiting for session directory")
            time.sleep(3)
        observer1.stop()
        observer1.join()

        # The console image contains text and a barcode
        # for the URL of the app, so it needs to know the 
        # IP address of the default interface
        logger.info("Initializing update_console_image package")
        update_console_image.initialize(
            session_dir = msw.session_dir, 
            ipaddr = getNetworkIp(),
            port=8080, 
            scheme="http",
            console_display_method=display_method, 
        )

        # msw2 = session_watcher.SessionWatcher(run_dir)
        msw2 = msw
        msw2.debouncer.start()
        observer2 = Observer()
        observer2.schedule(msw2,run_dir,recursive=True)
        observer2.start()
        while True:
            try:
                time.sleep(1)
            except Exception:
                traceback.print_exc()
                break         
        msw2.debouncer.stop()
        msw2.debouncer.join()
        observer2.stop()
        observer2.join()

    except Exception:
        traceback.print_exc()


