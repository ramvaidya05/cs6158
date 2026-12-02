DIGITS_LOWER = list("0123456789abcdef")
DIGITS_UPPER = list("0123456789ABCDEF")

def _char_digit_16(ch):
    code = ord(ch)
    if 0x30 <= code <= 0x39:
        return code - 0x30
    if 0x61 <= code <= 0x66:
        return code - 0x61 + 10
    if 0x41 <= code <= 0x46:
        return code - 0x41 + 10
    if 0xFF21 <= code <= 0xFF26:
        return code - 0xFF21 + 10
    if 0xFF41 <= code <= 0xFF46:
        return code - 0xFF41 + 10
    if 0xFF10 <= code <= 0xFF19:
        return code - 0xFF10
    return -1

def toDigit(ch, index):
    digit = _char_digit_16(ch)
    if digit == -1:
        raise ValueError(f"Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index:,d}.")
    return digit

def decodeHex(data):
    len_val = len(data)
    if (len_val & 1) != 0:
        raise ValueError(f"Odd number of characters {len_val:,d}.")
    out = bytearray(len_val >> 1)
    for i, j in enumerate(range(0, len_val, 2)):
        f = toDigit(data[j], j) << 4
        f |= toDigit(data[j + 1], j + 1)
        out[i] = f & 0xFF
    return list(out)

def encodeHex(data, toLowerCase=True):
    toDigits = DIGITS_LOWER if toLowerCase else DIGITS_UPPER
    out = []
    for b in data:
        out.append(toDigits[(0xF0 & b) >> 4])
        out.append(toDigits[0x0F & b])
    return out

def encodeHexString(data, toLowerCase=True):
    return "".join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == "encode":
        return encodeHexString(data, lower)
    elif operation == "decode":
        return decodeHex(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")