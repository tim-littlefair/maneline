#! python3
# update_console_image.py

import json
import logging
import os
import shutil
import subprocess
import sys
import time
import webbrowser 

# The logger is initialized in manage_console_display.py before this is imported
logger = logging.getLogger("console-display-app")

import split_preset_name
import summarize_signal_chain

_run_dir = None
_session_dir = None
_ipaddr = None
_webui_url = None
_icon_data_uri = None
_qrcode_data_uri = None
_svg_template = None
_console_display_callback = None
_amp_details_json_text = None
_preset_details_json_text = None

def generate_icon_data_uri(run_dir):
    global _run_dir, _icon_data_uri
    icon_png_fn = f"{run_dir}/web_ui/_static/maneline-icon-512x512.png"
    generation_outcome = subprocess.run(
        f"cat {icon_png_fn}|base64 --wrap=0",
        shell=True, capture_output=True, text=True
    )
    icon_data_base64=generation_outcome.stdout
    _icon_data_uri = f"data:image/png;base64,{icon_data_base64}"


def generate_qrcode_data_uri():
    global  _webui_url, _qrcode_data_uri
    generation_outcome = subprocess.run(
        f"zint -b QRCODE -d {_webui_url} --filetype=PNG --scale=4 --direct| base64 --wrap=0",
        shell=True, capture_output=True, text=True
    )
    qrcode_data_base64=generation_outcome.stdout
    _qrcode_data_uri = f"data:image/png;base64,{qrcode_data_base64}"


def initialize(session_dir, ipaddr, console_display_method=None, port=8080, scheme="http"):
    global _run_dir, _session_dir, _ipaddr, _webui_url, _svg_template, _console_display_callback
    logger.debug(">update_console_image.initialize")
    if session_dir.endswith("test") is False:
        _run_dir = os.path.join(session_dir,"..")
        generate_icon_data_uri(_run_dir)
    else:
        # test logic
        cda_dir = os.path.dirname(os.path.realpath(sys.argv[0]))
        _run_dir = os.path.dirname(cda_dir)
        generate_icon_data_uri(os.path.join(_run_dir,"web-app"))
        test_src_dir = os.path.join(cda_dir, "test")
        assert os.path.isdir(test_src_dir)
        if os.path.exists(session_dir):
            assert os.path.isdir(session_dir)
        else:
            shutil.copytree(test_src_dir, session_dir)
    _session_dir = os.path.realpath(session_dir)
    _ipaddr = ipaddr
    _webui_url = "{scheme}://{ipaddr}:{port}"
    generate_qrcode_data_uri()
    _svg_template = open(os.path.join(
        _run_dir, "console-display-app", "lcd-480x320-template.svg")
    ).read()
    if console_display_method == "--web":
        logger.info(f"web display invoked")
        _console_display_callback = display_method_web
    else:
        logger.info(f"no display invoked")
    logger.debug("<update_console_image.initialize")


def update_console_image(event_list):
    global _run_dir, _session_dir, _ipaddr, _webui_url, _svg_template, _console_display_callback 
    global _amp_details_json_text, _preset_details_json_text   
    logger.debug(">update_console_image.update_console_image")
    amp_details = None
    preset_details = None
    svg_fn = None
    try:
        new_amp_details_json_text = open(os.path.join(_session_dir,"amp-details.json")).read()
        new_preset_details_json_text = open(os.path.join(_session_dir,"preset-details.json")).read()
        if (
            (new_amp_details_json_text == _amp_details_json_text) and
            (new_preset_details_json_text == _preset_details_json_text)
        ):
            # Nothing has changed => no need to update screen
            logger.info("Neither JSON file has changed - screen will not be updated")
            pass
        else:
            _amp_details_json_text = new_amp_details_json_text
            _preset_details_json_text = new_preset_details_json_text
            amp_details = json.loads(_amp_details_json_text)
            preset_details  = json.loads(_preset_details_json_text)
            split_preset_name.split_preset_name(amp_details,preset_details)
            sigchain_lines = summarize_signal_chain.summarize_signal_chain(preset_details)
            for i in range(0,7):
                if i < len(sigchain_lines):
                    preset_details[f"psline{i+1}"] = sigchain_lines[i]
            svg_fn = generate_svg(amp_details, preset_details)
            if _console_display_callback is not None:
                logger.info("Updating display")
                _console_display_callback(svg_fn)
            else:
                logger.info("No callback - display will not be updated")
    except json.JSONDecodeError as e:
        logger.info("JSON decode failed at %d.%d",e.lineno, e.colno)
        logger.info(f"session_dir: {_session_dir}")
        logger.info(f"amp: {amp_details}")
        logger.info(f"preset: {preset_details}")
        logger.info(f"svg_fn: {svg_fn}")
    except FileNotFoundError as e:
        logger.exception(e)
        logger.info(f"session_dir: {_session_dir}")
        logger.info(f"amp: {amp_details}")
        logger.info(f"preset: {preset_details}")
        logger.info(f"svg_fn: {svg_fn}")
    logger.debug("<update_console_image.update_console_image")

def generate_svg(
        amp_details, preset_details,
):
    logger.debug(">update_console_image.generate_svg")
    if amp_details is None:
        amp_details = {}
    if preset_details is None:
        preset_details = {}
    svg_text = _svg_template
    svg_text = svg_text.replace("@ipaddress",_ipaddr)
    for key in amp_details.keys():
        value = amp_details.get(key,"?")
        if key == "swversion" and len(value)>14:
            value=value[0:14]
        svg_text = svg_text.replace("@"+key,value)
    svg_text = svg_text.replace("@icon_data_uri",_icon_data_uri)
    svg_text = svg_text.replace("@qrcode_data_uri",_qrcode_data_uri)
    svg_text = svg_text.replace("##",preset_details.get("psslot","??"))
    svg_text = svg_text.replace("@psname1",preset_details.get("psname1","????"))
    svg_text = svg_text.replace("@psname2",preset_details.get("psname2","????"))
    for i in range(0,8):
        key = f"psline{i}"
        svg_text = svg_text.replace(f"@{key}",preset_details.get(key,""))
    svg_fn = f"{_session_dir}/maneline_lcd-{time.time():.3f}.svg"
    open(svg_fn,"w").write(svg_text)
    logger.debug("<update_console_image.generate_svg")
    return svg_fn

def display_method_web(svg_fn):
    logger.debug(">update_console_image.display_method_web")
    webbrowser.get("firefox").open("file://" + os.path.join(_session_dir,svg_fn), new=0)
    logger.debug("<update_console_image.display_method_web")

if __name__ == "__main__":
    test_session_dir = os.path.realpath(sys.argv[1])
    initialize(test_session_dir,"127.0.0.1")

    # Quick and dirty tests
    def qadtest(amp_details, preset_details):
        svg_fn = generate_svg(amp_details,preset_details)
        webbrowser.open_new_tab("file://" + os.path.join(test_session_dir,svg_fn))

    # Neither amp nor preset details found
    qadtest({ },{ },)

    # amp details found but not preset
    qadtest(
        { "swversion": "9.9.999", "ampname": "test amp 9", "fwversion": "firmware 999.9" },
        { },
    )

    # amp details and preset details found
    qadtest(
        { "swversion": "9.9.999", "ampname": "test amp 9", "fwversion": "firmware 999.9" },
        {
            "psslot": "99",
            "psname1": "SPACES",
            "psname2": "GALORE",
            "psline1": "Stomp:  BigSquash",
            "psline2": "Mod:    OddFilter",
            "psline3": "Amp:    FutureRetro",
            "psline4": "Delay:  FunnyEcho",
            "psline5": "Reverb: CoolTheatre",
        },
    )
