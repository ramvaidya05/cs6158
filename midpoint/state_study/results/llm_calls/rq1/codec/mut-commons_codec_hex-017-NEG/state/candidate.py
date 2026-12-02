class DecoderException(Exception):
    pass

_DECIMAL_BASES = (48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016, 65296)
DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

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

toDigit = lambda ch, index: _to_digit(ord(ch) if isinstance(ch, str) else ch, index)

def _to_digit(cu: int, index: int) -> int:
    digit = _character_digit_radix_16(cu)
    if digit == -1:
        raise DecoderException(f'Illegal hexadecimal character 0x{cu & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data_chars = list(data)
    else:
        data_chars = data
    len_data = len(data_chars)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    out_len = len_data >> 1
    out = bytearray(out_len)
    decodeHex_full(data_chars, out, 0)
    return list(out)

def decodeHex_full(data, out, outOffset):
    len_data = len(data)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    outLen = len_data >> 1
    if len(out) - outOffset < outLen:
        raise DecoderException('Output array is not large enough to accommodate decoded data.')
    i = outOffset
    j = 0
    while j < len_data:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return outLen

def encodeHex(data, toLowerCase=True):
    return encodeHex_alphabet(data, toAlphabet(toLowerCase))

def encodeHex_alphabet(data, toDigits):
    dataLength = len(data)
    return encodeHex_full_enc(data, 0, dataLength, toDigits, [''] * (dataLength << 1), 0)

def encodeHex_full_enc(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        b_val = data[i] & 255
        out[j] = toDigits[(240 & b_val) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b_val]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')