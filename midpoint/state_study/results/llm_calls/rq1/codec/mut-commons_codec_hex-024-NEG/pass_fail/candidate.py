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
        raise ValueError(f'Illegal hexadecimal character 0x{(cu & 255):02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data_list = list(data)
    else:
        data_list = data
    len_data = len(data_list)
    if (len_data & 1) != 0:
        raise ValueError(f'Odd number of characters {len_data}.')
    outLen = len_data >> 1
    out = bytearray(outLen)
    for i in range(outLen):
        j = i * 2
        f = toDigit(data_list[j], j) << 4
        j += 1
        f |= toDigit(data_list[j], j)
        out[i] = f & 255
    return list(out)

def encodeHex(data, toLowerCase=True):
    toDigits = DIGITS_LOWER if toLowerCase else DIGITS_UPPER
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    j = 0
    for i in range(dataLength):
        b = data[i]
        out[j] = toDigits[(0xF0 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, toLowerCase=lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f'Unsupported operation: {operation}')
