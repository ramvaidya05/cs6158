class DecoderException(Exception):
    pass


def _to_digit(ch, index):
    try:
        digit = int(ch, 16)
        return digit
    except ValueError:
        raise DecoderException(f"Illegal hexadecimal character {ch} at index {index}")


def encode(data, lower=True):
    if data is None:
        return ""
    digits = "0123456789abcdef" if lower else "0123456789ABCDEF"
    res = []
    for b in data:
        b = b & 0xFF
        res.append(digits[(b >> 4) & 0x0F])
        res.append(digits[b & 0x0F])
    return "".join(res)


def decode(text):
    if text is None:
        return []
    if isinstance(text, (bytes, bytearray)):
        text = text.decode('utf-8')
    
    length = len(text)
    if (length & 0x01) != 0:
        raise DecoderException("Odd number of characters.")
    
    out = []
    for j in range(0, length, 2):
        f = _to_digit(text[j], j) << 4
        f = f | _to_digit(text[j + 1], j + 1)
        out.append(f & 0xFF)
    
    return out
