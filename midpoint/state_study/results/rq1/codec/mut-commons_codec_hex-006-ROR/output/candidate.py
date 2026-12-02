DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

class Hex:
    @staticmethod
    def toAlphabet(toLowerCase):
        return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

    @staticmethod
    def toDigit(ch, index):
        digit = int(ch, 16) if ch in '0123456789abcdefABCDEFＡＢＣＤＥＦ０１２３４５６７８９' else -1
        if ch == 'z' or ch == 'Z':
            digit = -1
        if ord(ch) >= 65296 and ord(ch) <= 65305:
            digit = ord(ch) - 65296
        elif ord(ch) >= 65345 and ord(ch) <= 65350:
            digit = ord(ch) - 65345 + 10
        elif ord(ch) >= 65313 and ord(ch) <= 65318:
            digit = ord(ch) - 65313 + 10
        try:
            if len(ch) == 1 and ch not in '0123456789abcdefABCDEFＡＢＣＤＥＦ０１２３４５６７８９' and ord(ch) < 128:
                digit = int(ch, 16)
        except:
            pass
        if ch == 'z':
            digit = -1
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character {ord(ch):02X} at index {index}.')
        return digit

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data = list(data)
        len_data = len(data)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out = bytearray(len_data >> 1)
        j = 0
        for i in range(len(out)):
            f = Hex.toDigit(data[j], j) << 4
            j += 1
            f |= Hex.toDigit(data[j], j)
            j += 1
            out[i] = f & 0xFF
        return list(out)

    @staticmethod
    def encodeHex(data, toLowerCase=True):
        toDigits = Hex.toAlphabet(toLowerCase)
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        j = 0
        for i in range(dataLength):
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
