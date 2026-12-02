DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class Hex:
    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = [ord(c) for c in data]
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
        return Hex.encodeHexBool(data, toLowerCase)

    @staticmethod
    def encodeHexBool(data, toLowerCase):
        return Hex.encodeHexDigits(data, Hex.toAlphabet(toLowerCase))

    @staticmethod
    def encodeHexDigits(data, toDigits):
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        return Hex.encodeHexFull(data, 0, dataLength, toDigits, out, 0)

    @staticmethod
    def encodeHexFull(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            out[j] = toDigits[(0xF0 & data[i]) >> 4]
            j += 1
            out[j] = toDigits[0x0F & data[i]]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        if isinstance(toLowerCase, bool):
            return ''.join(Hex.encodeHex(data, toLowerCase))
        else:
            return ''.join(Hex.encodeHex(data))

    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        if isinstance(ch, int):
            val = ch
        else:
            val = ord(ch)
        digit = -1
        if 48 <= val <= 57:
            digit = val - 48
        elif 97 <= val <= 102:
            digit = val - 97 + 10
        elif 65 <= val <= 70:
            digit = val - 65 + 10
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{val & 255:02X} at index {index}.')
        return digit

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
