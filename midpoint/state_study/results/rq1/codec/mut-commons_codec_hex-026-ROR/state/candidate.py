class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = list(data)
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out = bytearray(len_data >> 1)
        Hex.decodeHexChars(data, out, 0)
        return list(out)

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
            out[i] = f & 255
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
        return Hex.encodeHexBytes(data, 0, dataLength, toDigits, out, 0)

    @staticmethod
    def encodeHexBytes(data, dataOffset, dataLen, toDigits, out, outOffset):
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
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = Hex.characterDigit(ch, 16)
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.')
        return digit

    @staticmethod
    def characterDigit(ch, radix):
        code = ord(ch)
        if radix != 16:
            return -1
        if 48 <= code <= 57:
            return code - 48
        if 97 <= code <= 102:
            return code - 97 + 10
        if 65 <= code <= 70:
            return code - 65 + 10
        return -1

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
