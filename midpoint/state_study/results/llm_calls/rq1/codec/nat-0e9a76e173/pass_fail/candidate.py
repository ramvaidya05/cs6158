class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def decodeHex(data):
        out = bytearray(len(data) >> 1)
        Hex.decodeHex_chars(data, out, 0)
        return list(out)

    @staticmethod
    def decodeHex_chars(data, out, outOffset):
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f"Odd number of characters {len_data}.")
        outLen = len_data >> 1
        if len(out) - outOffset < outLen:
            raise ValueError("Output array is not large enough to accommodate decoded data.")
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
        return Hex.encodeHex_alphabet(data, Hex.toAlphabet(toLowerCase))

    @staticmethod
    def encodeHex_alphabet(data, toDigits):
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
        return "".join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase):
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = Hex.characterDigit(ch, 16)
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.")
        return digit

    @staticmethod
    def characterDigit(ch, radix):
        if len(ch) != 1:
            return -1
        c = ord(ch)
        if radix != 16:
            return -1
        if 48 <= c <= 57:
            return c - 48
        if 97 <= c <= 102:
            return c - 87
        if 65 <= c <= 70:
            return c - 55
        if c >= 128:
            if 65280 <= c <= 65535:
                adjusted = c - 65248
                if 48 <= adjusted <= 57:
                    return adjusted - 48
                if 97 <= adjusted <= 102:
                    return adjusted - 87
                if 65 <= adjusted <= 70:
                    return adjusted - 55
        return -1

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")