DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class Hex:
    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = list(data)
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out = bytearray(len_data >> 1)
        Hex.decodeHex_chars(data, out, 0)
        return list(out)

    @staticmethod
    def decodeHex_chars(data, out, outOffset):
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        outLen = len_data >> 1
        if len(out) - outOffset < outLen:
            raise ValueError('Output array is not large enough to accommodate decoded data.')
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
        return Hex.encodeHex_full(data, 0, dataLength, toDigits, out, 0)

    @staticmethod
    def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            out[j] = toDigits[(0xF0 & data[i]) >> 4]
            j += 1
            out[j] = toDigits[0x0F & data[i]]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return ''.join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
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
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{code & 0xFF:02X} at index {index}.')
        return digit

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
