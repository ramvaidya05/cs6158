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

to_digit = lambda ch, index: _to_digit(ord(ch) if isinstance(ch, str) else ch, index)

def _to_digit(cu: int, index: int) -> int:
    digit = _character_digit_radix_16(cu)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{cu & 0xFF:02X} at index {index}.')
    return digit

def decode_hex(data):
    if isinstance(data, str):
        code_units = _to_code_units(data)
    else:
        code_units = [ord(c) if isinstance(c, str) else c for c in data]
    length = len(code_units)
    if (length & 1) != 0:
        raise ValueError(f'Odd number of characters {length}.')
    out = []
    i = 0
    j = 0
    while j < length:
        f = _to_digit(code_units[j], j) << 4
        j += 1
        f |= _to_digit(code_units[j], j)
        j += 1
        out.append(f & 255)
        i += 1
    return out

def encode_hex(data, to_lower=True):
    digits = DIGITS_LOWER if to_lower else DIGITS_UPPER
    out = []
    for b in data:
        b_val = b & 255
        out.append(digits[(240 & b_val) >> 4])
        out.append(digits[15 & b_val])
    return out

def encode_hex_string(data, to_lower=True):
    return ''.join(encode_hex(data, to_lower))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encode_hex_string(data, to_lower=lower)
    elif operation == 'decode':
        return decode_hex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
