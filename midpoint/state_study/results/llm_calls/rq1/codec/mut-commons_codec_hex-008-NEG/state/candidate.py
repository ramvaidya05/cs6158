DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class DecoderException(Exception):
    pass

def toDigit(ch, index):
    digit = _character_digit_radix_16(ord(ch))
    if digit == -1:
        raise DecoderException(f"Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.")
    return digit

def _character_digit_radix_16(cu):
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

def decodeHex(data):
    if isinstance(data, str):
        data_chars = list(data)
    else:
        data_chars = data
    len_data = len(data_chars)
    if (len_data & 1) != 0:
        raise DecoderException(f"Odd number of characters {len_data}.")
    out = bytearray(len_data >> 1)
    i = 0
    j = 0
    while j < len_data:
        f = toDigit(data_chars[j], j) << 4
        j += 1
        f |= toDigit(data_chars[j], j)
        j += 1
        out[i] = f & 0xFF
        i += 1
    return list(out)

def encodeHex(data, toLowerCase=True):
    return encodeHex_alphabet(data, toAlphabet(toLowerCase))

def encodeHex_alphabet(data, toDigits):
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

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

class Hex:
    @staticmethod
    def decodeHex(data):
        return decodeHex(data)
    @staticmethod
    def encodeHex(data, toLowerCase=True):
        return encodeHex(data, toLowerCase)
    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return encodeHexString(data, toLowerCase)

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        return decodeHex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")
