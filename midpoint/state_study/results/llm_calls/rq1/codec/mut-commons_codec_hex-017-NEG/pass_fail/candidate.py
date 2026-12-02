class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data_list = [ord(c) for c in data]
        else:
            data_list = [ord(c) for c in data]
        return Hex.decodeHex_chars(data_list)

    @staticmethod
    def decodeHex_chars(data):
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out = bytearray(len_data >> 1)
        Hex._decodeHex_impl(data, out, 0)
        return list(out)

    @staticmethod
    def _decodeHex_impl(data, out, outOffset):
        len_data = len(data)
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
        return Hex._encodeHex_toDigits(data, Hex.toAlphabet(toLowerCase))

    @staticmethod
    def _encodeHex_toDigits(data, toDigits):
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        Hex._encodeHex_full(data, 0, dataLength, toDigits, out, 0)
        return out

    @staticmethod
    def _encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            val = data[i] & 0xFF
            out[j] = toDigits[(0xF0 & val) >> 4]
            j += 1
            out[j] = toDigits[0x0F & val]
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
        if isinstance(ch, str):
            code = ord(ch)
        else:
            code = ch
        digit = Hex._character_digit(code)
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{code & 0xFF:02X} at index {index}.')
        return digit

    @staticmethod
    def _character_digit(code):
        if 48 <= code <= 57:
            return code - 48
        if 97 <= code <= 102:
            return code - 97 + 10
        if 65 <= code <= 70:
            return code - 65 + 10
        if 65296 <= code <= 65305:
            return code - 65296
        if 65345 <= code <= 65350:
            return code - 65345 + 10
        if 65313 <= code <= 65318:
            return code - 65313 + 10
        return -1

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
