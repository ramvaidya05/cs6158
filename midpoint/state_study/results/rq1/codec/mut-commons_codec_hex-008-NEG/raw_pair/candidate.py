DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

_DECIMAL_BASES = (
    48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046,
    3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112,
    6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528,
    43216, 43264, 43472, 43504, 43600, 44016, 65296
)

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

def to_digit(ch_code: int, index: int) -> int:
    digit = _character_digit_radix_16(ch_code)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch_code & 0xFF:02X} at index {index}.')
    return digit

def decode_hex(data):
    if isinstance(data, str):
        data = _to_code_units(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise ValueError(f'Odd number of characters {len_data}.')
    out = []
    i = 0
    j = 0
    while j < len_data:
        f = to_digit(data[j], j) << 4
        j += 1
        f |= to_digit(data[j], j)
        j += 1
        out.append(f & 0xFF)
        i += 1
    return out

def encode_hex(data, to_lower=True):
    to_digits = DIGITS_LOWER if to_lower else DIGITS_UPPER
    data_length = len(data)
    out = [''] * (data_length << 1)
    j = 0
    for i in range(data_length):
        b = data[i]
        out[j] = to_digits[(0xF0 & b) >> 4]
        j += 1
        out[j] = to_digits[0x0F & b]
        j += 1
    return out

def encode_hex_string(data, to_lower=True):
    return ''.join(encode_hex(data, to_lower))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encode_hex_string(data, lower)
    elif operation == 'decode':
        return decode_hex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
