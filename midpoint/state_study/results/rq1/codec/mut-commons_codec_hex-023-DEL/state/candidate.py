_DECIMAL_BASES = (48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016, 65296)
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
    for base in _DECIMAL_BASES:
        if base <= cu < base + 10:
            return cu - base
    return -1

def _to_digit(cu: int, index: int) -> int:
    digit = _character_digit_radix_16(cu)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character {chr(cu)!r} at index {index}.')
    return digit

def decode_hex(data: str) -> list:
    code_units = _to_code_units(data)
    length = len(code_units)
    if length & 1 != 0:
        raise ValueError(f'Odd number of characters {length}.')
    out = []
    j = 0
    while j < length:
        f = _to_digit(code_units[j], j) << 4
        j += 1
        f |= _to_digit(code_units[j], j)
        j += 1
        val = f & 255
        if val > 127:
            val -= 256
        out.append(val)
    return out

def encode_hex_string(data: list, to_lower: bool=True) -> str:
    digits = DIGITS_LOWER if to_lower else DIGITS_UPPER
    out = []
    for b in data:
        b_val = b & 255
        out.append(digits[(240 & b_val) >> 4])
        out.append(digits[15 & b_val])
    return ''.join(out)

def run(operation: str, data, lower: bool=True):
    if operation == 'encode':
        return encode_hex_string(data, to_lower=lower)
    elif operation == 'decode':
        return decode_hex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
