DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class Hex:
    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = Hex.characterDigit(ch, 16)
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.')
        return digit

    @staticmethod
    def characterDigit(ch, radix):
        try:
            val = int(ch, radix)
            if 0 <= val < radix:
                return val
        except (ValueError, TypeError):
            pass
        cp = ord(ch)
        if 0xFF10 <= cp <= 0xFF19:
            return cp - 0xFF10
        if 0xFF21 <= cp <= 0xFF26:
            return cp - 0xFF21 + 10
        if 0xFF41 <= cp <= 0xFF46:
            return cp - 0xFF41 + 10
        return -1

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data_chars = list(data)
        else:
            data_chars = data
        len_val = len(data_chars)
        if (len_val & 1) != 0:
            raise ValueError(f'Odd number of characters {len_val}.')
        out = bytearray(len_val >> 1)
        Hex.decodeHexChars(data_chars, out, 0)
        return list(out)

    @staticmethod
    def decodeHexChars(data, out, outOffset):
        len_val = len(data)
        if (len_val & 1) != 0:
            raise ValueError(f'Odd number of characters {len_val}.')
        outLen = len_val >> 1
        if len(out) - outOffset < outLen:
            raise ValueError('Output array is not large enough to accommodate decoded data.')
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
            return Hex.encodeHexBytes(data, Hex.toAlphabet(toLowerCase))
        return Hex.encodeHexBytes(data, toLowerCase)

    @staticmethod
    def encodeHexBytes(data, toDigits):
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        Hex.encodeHexInternal(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    def encodeHexInternal(data, dataOffset, dataLen, toDigits, out, outOffset):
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

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
