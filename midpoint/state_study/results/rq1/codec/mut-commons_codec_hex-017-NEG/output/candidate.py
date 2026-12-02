DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

class Hex:
    @staticmethod
    def toAlphabet(toLowerCase: bool) -> list:
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch: str, index: int) -> int:
        digit = -1
        code = ord(ch)
        if 48 <= code <= 57:
            digit = code - 48
        elif 97 <= code <= 102:
            digit = code - 97 + 10
        elif 65 <= code <= 70:
            digit = code - 65 + 10
        elif 65296 <= code <= 65305:
            digit = code - 65296
        elif 65345 <= code <= 65350:
            digit = code - 65345 + 10
        elif 65313 <= code <= 65318:
            digit = code - 65313 + 10
        elif 1632 <= code <= 1641:
            digit = code - 1632
        elif 1776 <= code <= 1785:
            digit = code - 1776
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{code & 255:02X} at index {index}.')
        return digit

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data_chars = list(data)
        else:
            data_chars = [chr(b) for b in data]
        len_data = len(data_chars)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out = [0] * (len_data >> 1)
        Hex.decodeHexChars(data_chars, out, 0)
        return out

    @staticmethod
    def decodeHexChars(data, out, outOffset):
        len_data = len(data)
        outLen = len_data >> 1
        i = outOffset
        j = 0
        while j < len_data:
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
        out = [''] * (dataLength << 1)
        Hex.encodeHexBytes(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    def encodeHexBytes(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            out[j] = toDigits[(0xF0 & data[i]) >> 4]
            j += 1
<div>out[j] = toDigits[0x0F & data[i]]</div>
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return ''.join(Hex.encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')