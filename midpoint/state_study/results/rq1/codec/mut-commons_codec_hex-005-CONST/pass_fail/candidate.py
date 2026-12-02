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
    if 65296 <= cu <= 65305:
        return cu - 65296
    if 65345 <= cu <= 65350:
        return cu - 65345 + 10
    if 65313 <= cu <= 65318:
        return cu - 65313 + 10
    return -1

def toDigit(ch: int, index: int) -> int:
    digit = _character_digit_radix_16(ch)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        code_units = _to_code_units(data)
    else:
        code_units = [ord(c) for c in data]
    len_val = len(code_units)
    if (len_val & 1) != 0:
        raise ValueError(f'Odd number of characters {len_val}.')
    out = bytearray(len_val >> 1)
    decodeHex_array(code_units, out, 0)
    return list(out)

def decodeHex_array(data, out, outOffset):
    len_val = len(data)
    if (len_val & 1) != 0:
        raise ValueError(f'Odd number of characters {len_val}.')
    outLen = len_val >> 1
    if len(out) - outOffset < outLen:
        raise ValueError('Output array is not large enough to accommodate decoded data.')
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

def toAlphabet(toLowerCase: bool) -> list:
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
        out[j] = toDigits[15 & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')