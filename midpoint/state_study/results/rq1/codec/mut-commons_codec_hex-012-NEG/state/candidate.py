DIGITS_LOWER = list('0123456789abcdef')
DIGITS_UPPER = list('0123456789ABCDEF')

class DecoderException(Exception):
    pass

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
    digit = _character_digit_radix_16(ord(ch))
    if digit == -1:
        raise DecoderException(f'Illegal hexadecimal character 0x{ord(ch) & 255:02X} at index {index}.')
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data = list(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    out = bytearray(len_data >> 1)
    decodeHex_full(data, out, 0)
    return [b if b < 128 else b - 256 for b in out]

def decodeHex_full(data, out, outOffset):
    len_data = len(data)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    outLen = len_data >> 1
    if len(out) - outOffset < outLen:
        raise DecoderException('Output array is not large enough to accommodate decoded data.')
    i = outOffset
    j = 0
    while j < len_data:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 255
        i += 1
    return outLen

def toAlphabet(toLowerCase: bool) -> list:
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def encodeHex(data, toLowerCase=True):
    if isinstance(toLowerCase, bool):
        return encodeHex_digits(data, toAlphabet(toLowerCase))
    return encodeHex_digits(data, toLowerCase)

def encodeHex_digits(data, toDigits):
    dataLength = len(data)
    return encodeHex_full_enc(data, 0, dataLength, toDigits, [''] * (dataLength << 1), 0)

def encodeHex_full_enc(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        b = data[i] & 255
        out[j] = toDigits[(0xF0 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        if isinstance(data, str):
            data = [ord(c) for c in data]
        return encodeHexString(data, lower)
    elif operation == 'decode':
        res = decodeHex(data)
        return res
    else:
        raise ValueError(f'Unsupported operation: {operation}')