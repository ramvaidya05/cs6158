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

def to_digit(ch_code: int, index: int) -> int:
    digit = _character_digit_radix_16(ch_code)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{ch_code:02X} at index {index}.')
    return digit

def decode_hex(data):
    if isinstance(data, str):
        code_units = _to_code_units(data)
    else:
        code_units = [ord(c) for c in data]
    len_val = len(code_units)
    if (len_val & 1) != 0:
        raise ValueError(f'Odd number of characters {len_val}.')
    out = bytearray(len_val >> 1)
    decode_hex_impl(code_units, out, 0)
    return list(out)

def decode_hex_impl(data, out, out_offset):
    len_val = len(data)
    if (len_val & 1) != 0:
        raise ValueError(f'Odd number of characters {len_val}.')
    out_len = len_val >> 1
    if len(out) - out_offset < out_len:
        raise ValueError('Output array is not large enough to accommodate decoded data.')
    i = out_offset
    j = 0
    while j < len_val:
        f = to_digit(data[j], j) << 4
        j += 1
        f |= to_digit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return out_len

def encode_hex(data, to_lower=True):
    return encode_hex_to_chars(data, to_alphabet(to_lower))

def encode_hex_to_chars(data, to_digits):
    data_length = len(data)
    out = [''] * (data_length << 1)
    encode_hex_inner(data, 0, data_length, to_digits, out, 0)
    return out

def encode_hex_inner(data, data_offset, data_len, to_digits, out, out_offset):
    j = out_offset
    for i in range(data_offset, data_offset + data_len):
        b = data[i] & 255
        out[j] = to_digits[(240 & b) >> 4]
        j += 1
        out[j] = to_digits[0x0F & b]
        j += 1
    return out

def encode_hex_string(data, to_lower=True):
    return ''.join(encode_hex(data, to_lower))

def to_alphabet(to_lower):
    return DIGITS_LOWER if to_lower else DIGITS_UPPER

def run(operation, data, lower=True):
    if operation == 'encode':
        return encode_hex_string(data, to_lower=lower)
    elif operation == 'decode':
        return decode_hex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
