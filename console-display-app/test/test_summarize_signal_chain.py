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


    def test_with_default_details(self):
        amp_details = _load_test_json("amp-details.json")
        preset_details = _load_test_json("preset-details.json")
        summarized_preset_details = summarize_signal_chain(
            preset_details, 
            # Default parameters:
            # max_lines=7, max_line_length=85
        )
        print("Summary with default params:")
        print("\n".join(summarized_preset_details))
        assert summarized_preset_details[0].startswith("stomp:FiveBandEq1")


"""
    def test_start_of_a_captured_preset_reply(self):
        # The first bytes of the amp's current-preset reply (Driven Deluxe): 21 literals,
        # then a 5-byte match 20 bytes back, then literals up to the end of the sample.
        block = bytes.fromhex('f1067b226e6f646554797065223a22707265736574222c1400'
                              '404964223a')
        self.assertEqual(decompress(block), b'{"nodeType":"preset","nodeId":')

    def test_round_trip(self):
        preset = {'nodeType': 'preset', 'info': {'displayName': 'Echo Dome'},
                  'audioGraph': {'nodes': [{'nodeId': n, 'nodeType': 'dspUnit',
                                            'dspUnitParameters': {'bypass': False, 'level': 0.5}}
                                           for n in ('stomp', 'mod', 'amp', 'delay', 'reverb')]}}
        for data in (b'', b'x', b'abcd' * 3, b'a' * 300, json.dumps(preset).encode(), bytes(range(256)) * 3):
            block = compress(data)
            self.assertEqual(decompress(block), data)
        self.assertLess(len(compress(json.dumps(preset).encode())), len(json.dumps(preset)))

    def test_long_lengths(self):
        data = b'0123456789abcdef' * 40 + b'z' * 1000 + bytes(range(256))
        self.assertEqual(decompress(compress(data)), data)

    def test_malformed(self):
        for bad in (bytes.fromhex('f1'), bytes.fromhex('10'), bytes.fromhex('1041ff00'),
                    bytes.fromhex('104100')):
            with self.assertRaises(ValueError, msg=bad.hex()):
                decompress(bad)
"""    

if __name__ == '__main__':
    unittest.main()
