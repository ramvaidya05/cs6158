def run(operation, data, lower=True):
    if operation == 'encode':
        return encode_hex(data, lower)
    elif operation == 'decode':
        return decode_hex(data)
    raise ValueError(f"Unknown operation: {operation}")

def _to_digit(ch, index):
    try:
        digit = int(ch, 16)
        return digit
    except (ValueError, TypeError):
        raise ValueError(f"Illegal hexadecimal character {hex(ord(ch))} at index {index}")

def decode_hex(data):
    if not isinstance(data, str):
        raise ValueError("Data must be a string for decoding")
    
    length = len(data)
    if length % 2 != 0:
        raise ValueError(f"Odd number of characters: {length}")
    
    out = bytearray()
    for i in range(0, length, 2):
        high = _to_digit(data[i], i)
        low = _to_digit(data[i + 1], i + 1)
        out.append((high << 4) | low)
    return list(out)

def encode_hex(data, lower=True):
    if not isinstance(data, (list, bytes, bytearray)):
        raise ValueError("Data must be a list of bytes or byte-like object")
    
    digits = '0123456789abcdef' if lower else '0123456789ABCDEF'
    result = []
    for byte in data:
        if not 0 <= byte <= 255:
            raise ValueError(f"Byte value {byte} out of range")
        result.append(digits[(byte & 0xF0) >> 4])
        result.append(digits[byte & 0x0F])
    return ''.join(result)