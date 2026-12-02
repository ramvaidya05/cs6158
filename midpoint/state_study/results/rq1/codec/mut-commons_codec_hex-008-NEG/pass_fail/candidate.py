class Hex:
    DIGITS_LOWER = list('0123456789abcdef')
    DIGITS_UPPER = list('0123456789ABCDEF')

    @staticmethod
    def _to_code_units(s: str) -> list:
        units = []
        for ch in s:
            cp = ord(ch)
            if cp <= 65535:
                units.append(cp)
            else:
                cp -= 65536
                units.append(55296 + (cp >> 10))
                units.append(56320 + (cp & 1023))
        return units

    @staticmethod
    def _character_digit_radix_16(cu: int) -> int:
        if 48 <= cu <= 57:
            return cu - 48
        if 97 <= cu <= 102:
            return cu - 97 + 10
        if 65 <= cu <= 70:
            return cu - 65 + 10
        if 65296 <= cu <= 65305:
            return cu - 65296
        if 65345 <= cu <= 65350:
            return cu - 65345 + 10
        if 65313 <= cu <= 65318:
            return cu - 65313 + 10
        return -1

    @classmethod
    def toDigit(cls, ch: int, index: int) -> int:
        digit = cls._character_digit_radix_16(ch)
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{ch & 255:02X} at index {index}.')
        return digit

    @classmethod
    def decodeHex(cls, data):
        if isinstance(data, str):
            data_units = cls._to_code_units(data)
        else:
            data_units = list(data)
        len_data = len(data_units)
        if (len_data & 1) != 0:
            raise ValueError(f'Odd number of characters {len_data}.')
        out_len = len_data >> 1
        out = [0] * out_len
        cls._decodeHex(data_units, out, 0)
        return out

    @classmethod
    def _decodeHex(cls, data, out, outOffset):
        len_data = len(data)
        outLen = len_data >> 1
        i = outOffset
        j = 0
        while j < len_data:
            f = cls.toDigit(data[j], j) << 4
            j += 1
            f |= cls.toDigit(data[j], j)
            j += 1
            out[i] = f & 255
            i += 1
        return outLen

    @classmethod
    def encodeHex(cls, data, toLowerCase=True):
        if isinstance(toLowerCase, bool):
            toDigits = cls.toAlphabet(toLowerCase)
        else:
            toDigits = toLowerCase
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        cls._encodeHex(data, 0, dataLength, toDigits, out, 0)
        return out

    @classmethod
    def _encodeHex(cls, data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            b = data[i] & 255
            out[j] = toDigits[(240 & b) >> 4]
            j += 1
            out[j] = toDigits[0x0F & b]
            j += 1
        return out

    @classmethod
    def encodeHexString(cls, data, toLowerCase=True):
        return ''.join(cls.encodeHex(data, toLowerCase))

    @classmethod
    def toAlphabet(cls, toLowerCase: bool):
        return cls.DIGITS_LOWER if toLowerCase else cls.DIGITS_UPPER

def run(operation, data, lower=True):
    if operation == 'encode':
        if isinstance(data, str):
            data = [ord(c) & 0xFF for c in data]
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        res = Hex.decodeHex(data)
        return [int(b) for b in res]
    else:
        raise ValueError(f'Unsupported operation: {operation}')
