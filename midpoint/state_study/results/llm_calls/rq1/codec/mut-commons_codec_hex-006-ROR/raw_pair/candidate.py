DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

_DECIMAL_BASES = (48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016, 65296)

def _toCodeUnits(data):
    units = []
    for ch in data:
        cp = ord(ch)
        if cp <= 65535:
            units.append(cp)
        else:
            cp -= 65536
            units.append(55296 + (cp >> 10))
            units.append(56320 + (cp & 1023))
    return units

def characterDigit(cu, radix):
    if radix != 16:
        return -1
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

def toDigit(ch, index):
    digit = characterDigit(ch, 16)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch & 0xFF:02X} at index {index:,}.')
    return digit

def decodeHex(data, out=None, outOffset=0):
    if isinstance(data, str):
        data = _toCodeUnits(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise ValueError(f'Odd number of characters {len_data:,}.')
    outLen = len_data >> 1
    if out is None:
        out = [0] * outLen
    if len(out) - outOffset < outLen:
        raise ValueError('Output array is not large enough to accommodate decoded data.')
    for i in range(outOffset, outOffset + outLen):
        j = (i - outOffset) * 2
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        out[i] = f & 0xFF
    return out

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def encodeHex(data, toLowerCase=True):
    if isinstance(toLowerCase, bool):
        toDigits = toAlphabet(toLowerCase)
    else:
        toDigits = toLowerCase
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    return encodeHexRange(data, 0, dataLength, toDigits, out, 0)

def encodeHexRange(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        out[j] = toDigits[(0xF0 & data[i]) >> 4]
        j += 1
        out[j] = toDigits[0x0F & data[i]]
        j += 1
    if isinstance(out, list) and all(isinstance(x, str) for x in out):
        return out
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        res = decodeHex(data)
        return [x if x < 128 else x - 256 for x in res]
    else:
        raise ValueError(f'Unsupported operation: {operation}')
