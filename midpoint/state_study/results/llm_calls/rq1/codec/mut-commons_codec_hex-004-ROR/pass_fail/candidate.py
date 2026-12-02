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

    @staticmethod
    def toDigit(ch_code: int, index: int) -> int:
        digit = Hex._character_digit_radix_16(ch_code)
        if digit == -1:
            raise ValueError(f'Illegal hexadecimal character 0x{ch_code & 255:02X} at index {index}.')
        return digit

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            code_units = Hex._to_code_units(data)
        else:
            code_units = [ord(c) if isinstance(c, str) else c for c in data]
        len_val = len(code_units)
        if (len_val & 1) != 0:
            raise ValueError(f'Odd number of characters {len_val}.')
        out = bytearray(len_val >> 1)
        Hex._decodeHex_impl(code_units, out, 0)
        return list(out)

    @staticmethod
    def _decodeHex_impl(data, out, outOffset):
        len_val = len(data)
        outLen = len_val >> 1
        i = outOffset
        j = 0
        while j < len_val:
            f = Hex.toDigit(data[j], j) << 4
            j += 1
            f |= Hex.toDigit(data[j], j)
            j += 1
            out[i] = f & 255
            i += 1
        return outLen

    @staticmethod
    def encodeHex(data, toLowerCase=True):
        toDigits = Hex.toAlphabet(toLowerCase)
        dataLength = len(data)
        out = [''] * (dataLength << 1)
        return Hex._encodeHex_impl(data, 0, dataLength, toDigits, out, 0)

    @staticmethod
    def _encodeHex_impl(data, dataOffset, dataLen, toDigits, out, outOffset):
        j = outOffset
        for i in range(dataOffset, dataOffset + dataLen):
            b = data[i]
            out[j] = toDigits[(240 & b) >> 4]
            j += 1
            out[j] = toDigits[0x0F & b]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return ''.join(Hex.encodeHex(data, toLowerCase))

    @staticmethod
    def toAlphabet(toLowerCase=True):
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPPER

def run(operation, data, lower=True):
    if operation == 'encode':
        return Hex.encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
