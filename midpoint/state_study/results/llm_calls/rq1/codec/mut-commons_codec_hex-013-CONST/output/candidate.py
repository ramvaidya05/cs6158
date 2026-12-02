DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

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

def _character_digit_radix_16(cu: int) -> int:
    if 48 <= cu <= 57:
        return cu - 48
    if 97 <= cu <= 102:
        return cu - 97 + 10
    if 65 <= cu <= 70:
        return cu - 65 + 10
    return -1

def toDigit(ch: int, index: int) -> int:
    digit = _character_digit_radix_16(ch)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data = _to_code_units(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise ValueError(f'Odd number of characters {len_data}.')
    outLen = len_data >> 1
    out = [0] * outLen
    i = 0
    j = 0
    while j < len_data:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return out

def toAlphabet(toLowerCase: bool):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def encodeHex(data, toLowerCase=True):
    toDigits = toAlphabet(toLowerCase)
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    i = 0
    j = 0
    while i < dataLength:
        out[j] = toDigits[(240 & data[i]) >> 4]
        j += 1
        out[j] = toDigits[0x0F & data[i]]
        j += 1
        i += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

class Hex:
    @staticmethod
    def decodeHex(data):
        return decodeHex(data)
    @staticmethod
    def encodeHex(data, toLowerCase=True):
        return encodeHex(data, toLowerCase)
    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return encodeHexString(data, toLowerCase)

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')