import unicodedata

def character_digit_16(ch: str) -> int:
    if len(ch) != 1:
        return -1
    code = ord(ch)
    if 0x0030 <= code <= 0x0039:  # '0'-'9'
        return code - 0x0030
    if 0x0061 <= code <= 0x0066:  # 'a'-'f'
        return code - 0x0061 + 10
    if 0x0041 <= code <= 0x0046:  # 'A'-'F'
        return code - 0x0041 + 10
    if 0xFF10 <= code <= 0xFF19:  # Fullwidth '0'-'9'
        return code - 0xFF10
    if 0xFF41 <= code <= 0xFF46:  # Fullwidth 'a'-'f'
        return code - 0xFF41 + 10
    if 0xFF21 <= code <= 0xFF26:  # Fullwidth 'A'-'F'
        return code - 0xFF21 + 10
    try:
        if hasattr(unicodedata, "decimal"):
            val = unicodedata.decimal(ch, -1)
            if 0 <= val <= 9:
                return val
    except Exception:
        pass
    return -1

def encode(data: list, lower: bool = True) -> str:
    digits_lower = "0123456789abcdef"
    digits_upper = "0123456789ABCDEF"
    to_digits = digits_lower if lower else digits_upper
    out = []
    for b in data:
        b = b & 0xFF
        out.append(to_digits[(b >> 4) & 0x0F])
        out.append(to_digits[b & 0x0F])
    return "".join(out)

def decode(data: str) -> list:
    if len(data) % 2 != 0:
        raise ValueError("Odd number of characters.")
    out = []
    for i in range(0, len(data), 2):
        ch1 = data[i]
        d1 = character_digit_16(ch1)
        if d1 == -1:
            raise ValueError(f"Illegal hexadecimal character {ch1} at index {i}")
        ch2 = data[i + 1]
        d2 = character_digit_16(ch2)
        if d2 == -1:
            raise ValueError(f"Illegal hexadecimal character {ch2} at index {i + 1}")
        out.append((d1 << 4) | d2)
    return out

def run(operation: str, data, lower: bool = True):
    if operation == "encode":
        return encode(data, lower=lower)
    elif operation == "decode":
        return decode(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")
