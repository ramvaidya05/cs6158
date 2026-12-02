DIGITS_LOWER = [\u00270\u0027, \u00271\u0027, \u00272\u0027, \u00273\u0027, \u00274\u0027, \u00275\u0027, \u00276\u0027, \u00277\u0027, \u00278\u0027, \u00279\u0027, \u0027a\u0027, \u0027b\u0027, \u0027c\u0027, \u0027d\u0027, \u0027e\u0027, \u0027f\u0027]
DIGITS_UPPER = [\u00270\u0027, \u00271\u0027, \u00272\u0027, \u00273\u0027, \u00274\u0027, \u00275\u0027, \u00276\u0027, \u00277\u0027, \u00278\u0027, \u00279\u0027, \u0027A\u0027, \u0027B\u0027, \u0027C\u0027, \u0027D\u0027, \u0027E\u0027, \u0027F\u0027]

class DecoderException(ValueError):
    pass

class Hex:
    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = list(data)
        out = bytearray(len(data) >> 1)
        Hex._decodeHex_chars(data, out, 0)
        return [b & 0xFF for b in out]

    @staticmethod
    def _decodeHex_chars(data, out, outOffset):
        len_val = len(data)
        if (len_val & 1) != 0:
            raise DecoderException(f\u0027Odd number of characters {len_val}.\u0027)
        outLen = len_val >> 1
        if len(out) - outOffset < outLen:
            raise DecoderException(\u0027Output array is not large enough to accommodate decoded data.\u0027)
        i = outOffset
        j = 0
        while j < len_val:
            f = Hex.toDigit(data[j], j) << 4
            j += 1
            f |= Hex.toDigit(data[j], j)
            j += 1
            out[i] = f & 0xFF
            i += 1
        return outLen

    @staticmethod
    def encodeHex(data, toLowerCase=True):
        if isinstance(toLowerCase, bool):
            toDigits = Hex.toAlphabet(toLowerCase)
        else:
            toDigits = toLowerCase
        dataLength = len(data)
        out = [\u0027\u0027] * (dataLength << 1)
        Hex._encodeHex_bytes(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    _encodeHex_bytes = staticmethod(lambda data, dataOffset, dataLen, toDigits, out, outOffset: 
        [out.__setitem__(j + k * 2, toDigits[(0xF0 & data[dataOffset + k]) >> 4]) or \n         out.__setitem__(j + k * 2 + 1, toDigits[0x0F & data[dataOffset + k]]) 
         for k, j in enumerate(range(outOffset, outOffset + (dataLen * 2), 2))] and out or out)

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return \u0027\u0027.join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        if isinstance(ch, str):
            ch_code = ord(ch)
        else:
            ch_code = ch
        digit = -1
        if 48 <= ch_code <= 57:
            digit = ch_code - 48
        elif 97 <= ch_code <= 102:
            digit = ch_code - 97 + 10
        elif 65 <= ch_code <= 70:
            digit = ch_code - 65 + 10
        elif 65296 <= ch_code <= 65305:
            digit = ch_code - 65296
        elif 65345 <= ch_code <= 65350:
            digit = ch_code - 65345 + 10
        elif 65313 <= ch_code <= 65318:
            digit = ch_code - 65313 + 10
        if digit == -1:
            raise DecoderException(f\u0027Illegal hexadecimal character 0x{(ch_code & 0xFF):02X} at index {index}.\u0027)
        return digit

def run(operation, data, lower=True):
    if operation == \u0027encode\u0027:
        return Hex.encodeHexString(data, lower)
    elif operation == \u0027decode\u0027:
        return Hex.decodeHex(data)
    else:
        raise ValueError(f\u0027Unsupported operation: {operation}\u0027)