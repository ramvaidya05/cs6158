DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class DecoderException(ValueError):
    pass

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def toDigit(ch, index):
    digit = -1
    code = ord(ch)
    if 48 <= code <= 57:
        digit = code - 48
    elif 97 <= code <= 102:
        digit = code - 97 + 10
    elif 65 <= code <= 70:
        digit = code - 65 + 10
    elif code == 65296 or code == 65313 or code == 65345:
        digit = 0
    elif 65296 <= code <= 65305:
        digit = code - 65296
    elif 65313 <= code <= 65318:
        digit = code - 65313 + 10
    elif 65345 <= code <= 65350:
        digit = code - 65345 + 10
    if digit == -1:
        raise DecoderException(f"Illegal hexadecimal character 0x{code & 0xFF:02X} at index {index}.")
    return digit

def decodeHex(data):
    if isinstance(data, str):
        data = list(data)
    out = [0] * (len(data) >> 1)
    decodeHex_chars(data, out, 0)
    return [b & 0xFF for b in out]

def decodeHex_chars(data, out, outOffset):
    len_val = len(data)
    if (len_val & 1) != 0:
        raise DecoderException(f"Odd number of characters {len_val}.")
    outLen = len_val >> 1
    if len(out) - outOffset < outLen:
        raise DecoderException("Output array is not large enough to accommodate decoded data.")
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
    return encodeHex_digits(data, toAlphabet(toLowerCase))

def encodeHex_digits(data, toDigits):
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    return encodeHex_full(data, 0, dataLength, toDigits, out, 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        out[j] = toDigits[(0xF0 & data[i]) >> 4]
        j += 1
        out[j] = toDigits[0x0F & data[i]]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return "".join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")