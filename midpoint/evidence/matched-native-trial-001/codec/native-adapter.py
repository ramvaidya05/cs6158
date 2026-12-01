import sys
sys.path.insert(0,'/package')
from src.main.org.apache.commons.codec.binary.Hex import Hex
from src.main.org.apache.commons.codec.DecoderException import DecoderException

def run(operation, data, lower=True):
    try:
        if operation == "encode":
            return Hex.encodeHexString1(list(data), lower)
        return [value & 0xFF for value in Hex.decodeHex2(data)]
    except DecoderException as exc:
        raise ValueError(str(exc)) from exc
