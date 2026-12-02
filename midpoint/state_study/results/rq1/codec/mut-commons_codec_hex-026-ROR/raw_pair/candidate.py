DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class DecoderException(Exception):
    pass

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def toDigit(ch, index):
    digit = ord(ch) # simplified approximation for character digit radix 16
    # Java Character.digit emulation
    val = -1
    if '0' <= ch <= '9':
        val = ord(ch) - ord('0')
    elif 'a' <= ch <= 'f':
        val = ord(ch) - ord('a') + 10
    elif 'A' <= ch <= 'F':
        val = ord(ch) - ord('A') + 10
    elif '\uff10' <= ch <= '\uff19':
        val = ord(ch) - ord('\uff10')
    elif '\uff41' <= ch <= '\uff46':
        val = ord(ch) - ord('\uff41') + 10
    elif '\uff21' <= ch <= '\uff26':
        val = ord(ch) - ord('\uff21') + 10
    if val == -1:
        raise DecoderException("Illegal hexadecimal character")
    return val

def decodeHex(data):
    if isinstance(data, str):
        data = list(data)
    len_val = len(data)
    if (len_val & 1) != 0:
        raise DecoderException("Odd number of characters")
    out = bytearray(len_val >> 1)
    decodeHex_chars(data, out, 0)
    return [b if b < 128 else b - 256 for b in out]

def decodeHex_chars(data, out, outOffset):
    len_val = len(data)
    outLen = len_val >> 1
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
    return encodeHex_bytes(data, toAlphabet(toLowerCase))

def encodeHex_bytes(data, toDigits):
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    return encodeHex_full(data, 0, dataLength, toDigits, out, 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        b = data[i] & 0xFF
        out[j] = toDigits[(0xF0 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return "".join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        res = decodeHex(data)
        return res
    else:
        raise ValueError("Unsupported operation")
