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

def toDigit(ch_val: int, index: int) -> int:
    digit = _character_digit_radix_16(ch_val)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch_val & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data = _to_code_units(data)
    length = len(data)
    if length & 1 != 0:
        raise ValueError(f'Odd number of characters {length}.')
    out = [0] * (length >> 1)
    decodeHex_full(data, out, 0)
    return out

def decodeHex_full(data, out, out_offset):
    len_data = len(data)
    if (len_data & 1) != 0:
        raise ValueError(f'Odd number of characters {len_data}.')
    out_len = len_data >> 1
    if len(out) - out_offset < out_len:
        raise ValueError('Output array is not large enough to accommodate decoded data.')
    i = out_offset
    j = 0
    while j < len_data:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return out_len

def toAlphabet(to_lower: bool) -> list:
    return DIGITS_LOWER if to_lower else DIGITS_UPPER

def encodeHex(data, to_digits_or_lower=True):
    if isinstance(to_digits_or_lower, bool):
        to_digits = toAlphabet(to_digits_or_lower)
    else:
        to_digits = to_digits_or_lower
    return encodeHex_full(data, 0, len(data), to_digits, [''] * (len(data) << 1), 0)

def encodeHex_full(data, data_offset, data_len, to_digits, out, out_offset):
    j = out_offset
    for i in range(data_offset, data_offset + data_len):
        b = data[i]
        out[j] = to_digits[(240 & b) >> 4]
        j += 1
        out[j] = to_digits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, to_lower=True):
    return ''.join(encodeHex(data, to_lower))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, to_lower=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
