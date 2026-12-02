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
        out = [0] * (len_data >> 1)
        Hex.decodeHexChars(data, out, 0)
        return out

    @staticmethod
    def decodeHexChars(data, out, outOffset):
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
        toDigits = Hex.toAlphabet(toLowerCase)
        return Hex.encodeHexBytes(data, 0, len(data), toDigits, [''] * (len(data) << 1), 0)

    @staticmethod
    def encodeHexBytes(data, dataOffset, dataLen, toDigits, out, outOffset):
        i = dataOffset
        j = outOffset
        while i < dataOffset + dataLen:
            out[j] = toDigits[(0xF0 & data[i]) >> 4]
            j += 1
            out[j] = toDigits[0x0F & data[i]]
            j += 1
            i += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return ''.join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = ord(ch)
        if 48 <= digit <= 57:
            val = digit - 48
        elif 97 <= digit <= 102:
            val = digit - 97 + 10
        elif 65 <= digit <= 70:
            val = digit - 65 + 10
        elif 65296 <= digit <= 65305:
            val = digit - 65296
        elif 65345 <= digit <= 65350:
            val = digit - 65345 + 10
        elif 65313 <= digit <= 65318:
            val = digit - 65313 + 10
        else:
            val = -1
        if val == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.')
        return val

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
