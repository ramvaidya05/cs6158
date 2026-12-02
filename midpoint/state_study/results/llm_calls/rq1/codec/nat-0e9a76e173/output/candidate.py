class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = list(data)
        out = bytearray(len(data) >> 1)
        Hex.decodeHexBytes(data, out, 0)
        return list(out)

    @staticmethod
    def decodeHexBytes(data, out, outOffset):
        len_val = len(data)
        if (len_val & 1) != 0:
            raise ValueError(f"Odd number of characters {len_val}.")
        outLen = len_val >> 1
        if len(out) - outOffset < outLen:
            raise ValueError("Output array is not large enough to accommodate decoded data.")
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
        return Hex.encodeHexFromList(data, Hex.toAlphabet(toLowerCase))

    @staticmethod
    def encodeHexFromList(data, toDigits):
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        return Hex.encodeHexInternal(data, 0, dataLength, toDigits, out, 0)

    @staticmethod
    def encodeHexInternal(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            b = data[i]
            out[j] = toDigits[(0xF0 & b) >> 4]
            j += 1
            out[j] = toDigits[0x0F & b]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return "".join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase):
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = Hex.characterDigit16(ch)
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.")
        return digit

    @staticmethod
    def characterDigit16(ch):
        code = ord(ch)
        if 48 <= code <= 57:
            return code - 48
        if 97 <= code <= 102:
            return code - 87
        if 65 <= code <= 70:
            return code - 55
        if 65312 <= code <= 65317:
            return code - 65303
        if 65345 <= code <= 65350:
            return code - 65335
        return -1

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")