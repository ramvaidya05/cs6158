class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def toDigit(ch, index):
        code = ord(ch)
        digit = -1
        if 48 <= code <= 57:
            digit = code - 48
        elif 97 <= code <= 102:
            digit = code - 87
        elif 65 <= code <= 70:
            digit = code - 55
        elif 65312 <= code <= 65321:
            digit = code - 65304
        elif 65345 <= code <= 65350:
            digit = code - 65337
        elif 65313 <= code <= 65318:
            digit = code - 65301
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{code & 0xFF:02X} at index {index}.")
        return digit

    @staticmethod
    def decodeHex(data):
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f"Odd number of characters {len_data}.")
        out = [0] * (len_data >> 1)
        Hex.decodeHex_arr(data, out, 0)
        return out

    @staticmethod
    def decodeHex_arr(data, out, outOffset):
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f"Odd number of characters {len_data}.")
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
        digits = Hex.toAlphabet(toLowerCase)
        return Hex.encodeHex_digits(data, digits)

    @staticmethod
    def encodeHex_digits(data, toDigits):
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

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        if isinstance(data, str):
            chars = list(data)
        else:
            chars = data
        decoded = Hex.decodeHex(chars)
        return [b if b < 128 else b - 256 for b in decoded]
    else:
        raise ValueError(f"Unsupported operation: {operation}")