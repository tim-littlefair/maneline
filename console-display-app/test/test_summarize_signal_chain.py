import json
import logging
import os
import sys
import unittest
from pathlib import Path

_testfile = Path(__file__).resolve()
_testdir = _testfile.parents[0]
sys.path.insert(0, str(_testfile.parents[1]))

# Initialize the logger importing the package under test
logger = logging.getLogger("console-display-app")
logging.basicConfig(level=logging.DEBUG)


from summarize_signal_chain import summarize_signal_chain

def _load_test_json(filename):
    json_stream = open(os.path.join(_testdir,filename))
    retval = json.load(json_stream)
    json_stream.close()
    return retval


class SummarizeSignalChainTests(unittest.TestCase):


    def test_lt40s_fender_clean(self):
        amp_details = _load_test_json("amp-details.json")
        preset_details = _load_test_json("preset-details_lt40s_01-fender-clean.json")
        summarized_preset_details = summarize_signal_chain(
            preset_details, 
            # Default parameters:
            # max_lines=7, max_line_length=85
        )
        print("\nSummary with default params:")
        print("\n".join(summarized_preset_details))
        assert summarized_preset_details[0].startswith("stomp:SimpleCompressor")

    def test_lt40s_solo_midboost(self):
        amp_details = _load_test_json("amp-details.json")
        preset_details = _load_test_json("preset-details_lt40s_08-solo-midboost.json")
        summarized_preset_details = summarize_signal_chain(
            preset_details, 
            # Default parameters:
            # max_lines=7, max_line_length=85
        )
        print("\nSummary with default params:")
        print("\n".join(summarized_preset_details))
        assert summarized_preset_details[0].startswith("stomp:FiveBandEq1")

    def test_mIv2_chimey_deluxe(self):
        amp_details = _load_test_json("amp-details.json")
        preset_details = _load_test_json("preset-details_mIv2_23-chimey-deluxe.json")
        summarized_preset_details = summarize_signal_chain(
            preset_details, 
            # Default parameters:
            # max_lines=7, max_line_length=85
        )
        print("\nSummary with default params:")
        print("\n".join(summarized_preset_details))
        assert summarized_preset_details[0].startswith("stomp:Compressor")


if __name__ == '__main__':
    unittest.main()
