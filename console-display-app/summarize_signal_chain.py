#! python3

# The purpose of the function(s) in this file is to enable the 
# manage_lcd_unit.py script to convert a preset-details.json file
# saved by the Java CLI app into an array of strings, each of which 
# summarizes the state of a single DSP unit in the signal chain.

import sys
import json
import logging
import math
import sys
from io import StringIO

logger = logging.getLogger("console-display-app")

def _dump_line_removal_reason(line_being_removed, reason, lines_after):
    logger.debug("Removing line: " + line_being_removed)
    logger.debug("Because: " + reason)
    logger.debug("Lines after:\n" + "\n".join(lines_after))

def _render_value(name, value):
    if False:
        # placeholder for special handling
        return value
    elif name=="volume":
        return f"{value:0.1f}dB"
    elif name in ("gain", "ratio"):
        return f"{value:0.2f}"
    elif name in ("tapTimeBPM"):
        return f"{int(value+0.5)}"
    elif isinstance(value,(int,float)):
        # The majority of numeric parameters in 
        # the JSON format used by the LT/mobile
        # companion apps are in the range 0.0 
        # to 1.0 but the UXs of both the 
        # companion apps and the displays on the
        # amps themselves render them as a knob 
        # position in the range 1.0 to 10.0.  
        # The float value range is divided into 
        # 91 segments, of which the 89 non-end 
        # segments each map to 1/90th of the 
        # knob position range, and the two end
        # segments each map to 1/180th of the
        # knob position range.
        half_segment_index = int(math.floor((value*180.0)))
        kpvalue = 1.0 + (0.1 * math.floor((half_segment_index+1)/2.0))
        return f"{kpvalue:0.1f}"
    else:
        return value

def _render_param(param_details, param_name):
    if (
        (param_name not in param_details) or 
        (param_name.startswith("other")) or
        ("#" in param_name) or
        (param_name in ( 
            "bypass", "bypassType", "cab", "cabsimType", 
            "gateDetectorPosition", "gatePreset"
        ))
    ):
        return ""
    else:
        param_value = _render_value(param_name, param_details[param_name])
        related_param_names = []
        if param_value is None:
            return ""
        elif param_value is False:
            # noiseGate etc: if a feature is turned off other params
            # related to it are not worth showing
            related_param_names += [ 
                pn for pn in param_details.keys() 
                if pn>param_name and pn.startswith(param_name) 
            ]
        elif param_value == "off":
            # noiseGate etc: if a feature is turned off other params
            # related to it are not worth showing
            for rpn in related_param_names:
                del param_details[rpn]
        return f" {param_name}={param_value}"

def _filter_least_useful_lines(pslines, max_lines):
    for line in reversed(pslines):
        if "Passthru" in line:
            pslines.remove(line)
    remove_amp_continuation_lines = False
    while(len(pslines)>max_lines):
        non_amp_continuation_found = False
        for line_pos in range(len(pslines)-1, -1, -1):
            removal_candidate_line_text = pslines[line_pos]
            if (
                (remove_amp_continuation_lines is True) and
                removal_candidate_line_text.startswith("amp: ")
            ):
                logger.info(f"Filtering amp continuation line> {removal_candidate_line_text}")
                pslines.remove(removal_candidate_line_text)
                break
            elif ": " in removal_candidate_line_text:
                logger.info(f"Filtering non-amp continuation line> {removal_candidate_line_text}")
                pslines.remove(removal_candidate_line_text)
                non_amp_continuation_found = True
                break
        if non_amp_continuation_found:
            continue
        elif remove_amp_continuation_lines is False:
            # no more non-amp continuations - have to 
            # remove amp continuations
            remove_amp_continuation_lines = True
        else:
            break


def summarize_signal_chain(preset_details, max_lines=7, max_line_length=90):
    retval = []
    for du in preset_details["dspUnits"]:
        unit_description_sio = StringIO()
        unit_description_sio.write(f'{du["du_type"]}:{du["du_name"]}')
        del du["du_type"]
        del du["du_name"]
        for param_name in ( "gain", "volume", "treb", "treble", "high", "highmid" "mid", "middle", "low", "lowmid", "bass" ):
            if param_name in du:
                unit_description_sio.write(_render_param(du, param_name))
                del du[param_name]
        while len(du.keys())>0:
            param_name = sorted(du.keys())[0]
            param_rendered = _render_param(du, param_name)
            unit_description_sio.write(param_rendered)
            del du[param_name]
        retval += [ unit_description_sio.getvalue() ]
    # Iterate the lines backwards looking for ones which need to be split:
    i = len(retval)
    while(i>0):
        i = i - 1
        if len(retval[i])>max_line_length:
            split_pos = retval[i][0:max_line_length-4].rfind(' ')
            retval.insert(i+1,"> " + retval[i][split_pos+1:])
            retval[i] = retval[i][0:split_pos]+" ..."
            i = len(retval)
    if False and len(unit_description_sio.getvalue()) + len(param_rendered) > max_line_length:
        retval += [ unit_description_sio.getvalue() ]
        # Create a second line for the amp for additional params
        unit_description_sio = StringIO()
        unit_description_sio.write(f'{du_type}:{" "*(len(du_name)-1)}')

    _filter_least_useful_lines(retval,max_lines)
    return retval

if __name__ == "__main__":
    # Interactive test
    preset_details = json.load(open(sys.argv[1]))
    sigchain_summary = summarize_signal_chain(preset_details)
    print(preset_details["psname_full"]+"\n" + "\n".join(sigchain_summary))
    