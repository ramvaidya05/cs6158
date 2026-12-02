DIGITS_LOWER = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "a", "b", "c", "d", "e", "f"]
DIGITS_UPPER = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "A", "B", "C", "D", "E", "F"]

class Hex:
    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        cu = ord(ch)
        digit = -1
        if 48 <= cu <= 57:
            digit = cu - 48
        elif 97 <= cu <= 102:
            digit = cu - 97 + 10
        elif 65 <= cu <= 70:
            digit = cu - 65 + 10
        elif 65296 <= cu <= 65305:
            digit = cu - 65296
        elif 65345 <= cu <= 65350:
            digit = cu - 65345 + 10
        elif 65313 <= cu <= 65318:
            digit = cu - 65313 + 10
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{(ch & chr(255)) if isinstance(ch, int) else ord(ch) & 255:02X} at index {index:,}.")
        return digit

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data_chars = list(data)
        else:
            data_chars = data
        len_data = len(data_chars)
        if (len_data & 1) != 0:
            raise ValueError(f"Odd number of characters {len_data:,}.")
        outLen = len_data >> 1
        out = bytearray(outLen)
        Hex.decodeHexChars(data_chars, out, 0)
        return list(out)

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
        Hex.encodeHexBytes(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    def encodeHexBytes(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            out[j] = toDigits[(240 & data[i]) >> 4]
            j += 1
            out[j] = toDigits[0x0F & data[i]]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return "".join(Hex.encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == "encode":
        return Hex.encodeHexString(data, lower)
    elif operation == "decode":
        return Hex.decodeHex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")
