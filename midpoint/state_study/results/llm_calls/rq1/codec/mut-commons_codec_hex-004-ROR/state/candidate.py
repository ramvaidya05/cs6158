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

_DECIMAL_BASES = (48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016, 65296)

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
    for base in _DECIMAL_BASES:
        if base <= cu < base + 10:
            return cu - base
    return -1

def toDigit(ch_val: int, index: int) -> int:
    digit = _character_digit_radix_16(ch_val)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch_val & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        code_units = _to_code_units(data)
    else:
        code_units = [ord(c) if isinstance(c, str) else c for c in data]
    len_val = len(code_units)
    if (len_val & 1) != 0:
        raise ValueError(f'Odd number of characters {len_val}.')
    out = bytearray(len_val >> 1)
    decodeHex_full(code_units, out, 0)
    return list(out)

def decodeHex_full(data, out, outOffset):
    len_val = len(data)
    outLen = len_val >> 1
    i = outOffset
    j = 0
    while j < len_val:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return outLen

def toAlphabet(toLowerCase: bool):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def encodeHex(data, toLowerCase=True):
    if isinstance(toLowerCase, bool):
        toDigits = toAlphabet(toLowerCase)
    else:
        toDigits = toLowerCase
    return encodeHex_digits(data, toDigits)

def encodeHex_digits(data, toDigits):
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    return encodeHex_full(data, 0, dataLength, toDigits, out, 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        b = data[i] & 255
        out[j] = toDigits[(240 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
