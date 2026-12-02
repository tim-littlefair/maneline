#! python3
# update_console_image.py

import os
import subprocess
import time


_run_dir = None
_session_dir = None
_ipaddr = None
_webui_url = None
_icon_data_uri = None
_qrcode_data_uri = None
_svg_template = None

def generate_icon_data_uri():
    global _icon_data_uri
    generation_outcome = subprocess.run(
        f"cat {_run_dir}/web_ui/_static/maneline-icon-512x512.png|base64 --wrap=0",
        shell=True, capture_output=True, text=True
    )
    icon_data_base64=generation_outcome.stdout
    _icon_data_uri = f"data:image/png;base64,{icon_data_base64}"


def generate_qrcode_data_uri():
    global _qrcode_data_uri
    generation_outcome = subprocess.run(
        f"zint -b QRCODE -d {_webui_url} --filetype=PNG --scale=4 --direct| base64 --wrap=0",
        shell=True, capture_output=True, text=True
    )
    qrcode_data_base64=generation_outcome.stdout
    _qrcode_data_uri = f"data:image/png;base64,{qrcode_data_base64}"


def initialize(session_dir, ipaddr, port=8080, scheme="http"):
    global _run_dir, _session_dir, _ipaddr, _webui_url, _svg_template
    if session_dir.endswith("test"):
        _run_dir = "."
    else:
        _run_dir = os.path.join(session_dir,"..")
    _session_dir = session_dir
    _ipaddr = ipaddr
    _webui_url = "{scheme}://{ipaddr}:{port}"
    generate_icon_data_uri()
    generate_qrcode_data_uri()
    _svg_template = open(os.path.join(
        _run_dir, "console-display-app", "lcd-480x320-template.svg")
    ).read()

def update_console_image(event_list):
    print("GPI")
    pass

def generate_svg(
        amp_details, preset_details,
):
    svg_text = _svg_template
    svg_text = svg_text.replace("@ipaddress",_ipaddr)
    for key in amp_details.keys():
        value = amp_details.get(key,"?")
        if key == "swversion" and len(value)>14:
            value=value[0:14]
        svg_text = svg_text.replace("@"+key,value)
    for key in preset_details.keys():
        if key == "psslot":
            svg_text = svg_text.replace("##",preset_details.get(key,"?"))
        else:             
            svg_text = svg_text.replace("@"+key,str(preset_details.get(key,"?")))
    svg_text = svg_text.replace("@icon_data_uri",_icon_data_uri)
    svg_text = svg_text.replace("@qrcode_data_uri",_qrcode_data_uri)
    svg_fn = f"{_session_dir}/maneline_lcd-{time.time():.3f}.svg"
    open(svg_fn,"w").write(svg_text)
    return svg_fn


if __name__ == "__main__":
    # Quick and dirty test - should be run from root of project
    initialize("console-display-app/test","127.0.0.1")
    print(_svg_template)
    amp_details = {}
    preset_details = {}
    generate_svg(amp_details,preset_details)

