DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class DecoderException(Exception):
    pass

def decodeHex(data):
    if isinstance(data, str):
        data = list(data)
    return decodeHex_chars(data)

def decodeHex_chars(data):
    out = [0] * (len(data) >> 1)
    decodeHex_full(data, out, 0)
    return out

def decodeHex_full(data, out, outOffset):
    len_val = len(data)
    if (len_val & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_val}.')
    outLen = len_val >> 1
    if len(out) - outOffset < outLen:
        raise DecoderException('Output array is not large enough to accommodate decoded data.')
    i = outOffset
    j = 0
    while j < len_val:
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        j += 1
        out[i] = f & 0xFF
        i += 1
    return outLen

def encodeHex(data, toLowerCase=True):
    return encodeHex_alphabet(data, toAlphabet(toLowerCase))

def encodeHex_alphabet(data, toDigits):
    dataLength = len(data)
    return encodeHex_full(data, 0, dataLength, toDigits, [''] * (dataLength << 1), 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    i = dataOffset
    j = outOffset
    while i < dataOffset + dataLen:
        out[j] = toDigits[(0xF0 & data[i]) >> 4]
        j += 1
        out[j] = toDigits[0x0F & data[i]]
        j += 1
        i += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return ''.join(encodeHex(data, toLowerCase))

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def toDigit(ch, index):
    digit = int(ord(ch)) # fallback approximation or standard int(..., 16) if strict
    # Java Character.digit(ch, 16)
    val = ord(ch)
    d = -1
    if 48 <= val <= 57:
        d = val - 48
    elif 97 <= val <= 102:
        d = val - 87
    elif 65 <= val <= 70:
        d = val - 55
    elif 65296 <= val <= 65305:
        d = val - 65296
    elif 65345 <= val <= 65350:
        d = val - 65321
    elif 65313 <= val <= 65318:
        d = val - 65287
    if d == -1:
        raise DecoderException(f'Illegal hexadecimal character 0x{val & 0xFF:02X} at index {index}.')
    return d

def run(operation, data, lower=True):
    if operation == 'encode':
        if isinstance(data, str):
            data = [ord(c) & 0xFF for c in data]
        return encodeHexString(data, lower)
    elif operation == 'decode':
        try:
            res = decodeHex(data)
            return res
        except DecoderException as e:
            raise ValueError(str(e))
    else:
        raise ValueError(f'Unsupported operation: {operation}')
