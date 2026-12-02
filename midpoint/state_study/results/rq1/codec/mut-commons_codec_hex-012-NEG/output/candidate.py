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

def toDigit(ch: str, index: int) -> int:
    cu = ord(ch)
    digit = _character_digit_radix_16(cu)
    if digit == -1:
        raise ValueError(f'Illegal hexadecimal character 0x{cu & 255:02X} at index {index}.')
    return digit

def decodeHex(data: str) -> list:
    length = len(data)
    if (length & 1) != 0:
        raise ValueError(f'Odd number of characters {length}.')
    out = []
    i = 0
    j = 0
    while j < length:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out.append(f & 255)
    return out

def encodeHex(data: list, toLowerCase: bool = True) -> list:
    digits = DIGITS_LOWER if toLowerCase else DIGITS_UPPER
    dataLength = len(data)
    out = []
    for i in range(dataLength):
        b = data[i] & 255
        out.append(digits[(240 & b) >> 4])
        out.append(digits[0x0F & b])
    return out

def encodeHexString(data: list, toLowerCase: bool = True) -> str:
    return ''.join(encodeHex(data, toLowerCase))

def run(operation: str, data, lower: bool = True):
    if operation == 'encode':
        return encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
