DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

class DecoderException(ValueError):
    pass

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
    if 1632 <= cu <= 1641:
        return cu - 1632
    return -1

def toDigit(ch: str, index: int) -> int:
    cu = ord(ch)
    digit = _character_digit_radix_16(cu)
    if digit == -1:
        raise DecoderException(f'Illegal hexadecimal character 0x{ch & 0xFF:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data_chars = list(data)
    else:
        data_chars = [chr(b) for b in data]
    len_data = len(data_chars)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    out = bytearray(len_data >> 1)
    i = 0
    j = 0
    while j < len_data:
        f = toDigit(data_chars[j], j) << 4
        j += 1
        f |= toDigit(data_chars[j], j)
        j += 1
        out[i] = f & 0xFF
        i += 1
    return list(out)

def encodeHex(data, toLowerCase=True):
    return encodeHex_with_digits(data, toAlphabet(toLowerCase))

def encodeHex_with_digits(data, toDigits):
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    j = 0
    for i in range(dataLength):
        b = data[i]
        out[j] = toDigits[(0xF0 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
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
