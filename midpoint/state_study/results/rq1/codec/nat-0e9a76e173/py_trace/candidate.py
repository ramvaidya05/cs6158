class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPpper = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def toAlphabet(toLowerCase):
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPpper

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
        elif 65312 <= code <= 65317:
            digit = code - 65287
        elif 65296 <= code <= 65305:
            digit = code - 65280
        elif 65345 <= code <= 65350:
            digit = code - 65319
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{code & 0xFF:02X} at index {index}.")
        return digit

    @staticmethod
    def decodeHex(data):
        out = bytearray(len(data) >> 1)
        Hex.decodeHex_with_out(data, out, 0)
        return list(out)

    @staticmethod
    def decodeHex_with_out(data, out, outOffset):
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
        if isinstance(toLowerCase, bool):
            toDigits = Hex.toAlphabet(toLowerCase)
        else:
            toDigits = toLowerCase
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        Hex.encodeHex_into(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    def encodeHex_into(data, dataOffset, dataLen, toDigits, out, outOffset):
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

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        if isinstance(data, list):
            chars = "".join(chr(b) for b in data)
        else:
            chars = data
        return Hex.decodeHex(chars)
    else:
        raise ValueError(f"Unsupported operation: {operation}")
