

# The parameter names in this array will be assigned priority in order of mention from 
# highest first to lowest last.
# The last item will be assigned priority 1, which will mean it ranks ahead
# of any paramenter names not mentioned at all
_HIGH_PRIORITY_PARAMS = [
    # knob labels and EQ levels
    "gain", "volume", "treble", "treb", "trebmid", "middle" "mid", "bassmid", "bass", "master",
]

# parameter names at tuple[0] in this array will be assigned priority -100 if any condition value 
# at tuple[1] is found.  If the tuple has a third element it is a list of other parameter names
# which should also be assigned priority -100 if a condition value is found.
# If none of the values at tuple[1] is found, the parameter and 
_CONDITIONAL_PRIORITY_PARAMS = 

_
class ParameterPriorityStore(dict):
