DIGITS_LOWER = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "a", "b", "c", "d", "e", "f"]
DIGITS_UPPER = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "A", "B", "C", "D", "E", "F"]

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def toDigit(ch, index):
    digit = ord(ch)
    if 48 <= digit <= 57:
        val = digit - 48
    elif 97 <= digit <= 102:
        val = digit - 97 + 10
    elif 65 <= digit <= 70:
        val = digit - 65 + 10
    elif 65296 <= digit <= 65305:
        val = digit - 65296
    elif 65345 <= digit <= 65350:
        val = digit - 65345 + 10
    elif 65313 <= digit <= 65318:
        val = digit - 65313 + 10
    else:
        val = -1
    if val == -1:
        raise ValueError("Illegal hexadecimal character")
    return val

def decodeHex(data):
    if isinstance(data, str):
        data = list(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise ValueError("Odd number of characters")
    out = bytearray(len_data >> 1)
    decodeHex_impl(data, out, 0)
    return list(out)

def decodeHex_impl(data, out, outOffset):
    len_data = len(data)
    outLen = len_data >> 1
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

def encodeHex(data, toLowerCase=True):
    return encodeHex_digits(data, toAlphabet(toLowerCase))

def encodeHex_digits(data, toDigits):
    dataLength = len(data)
    out = [''] * (dataLength << 1)
    return encodeHex_full(data, 0, dataLength, toDigits, out, 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        out[j] = toDigits[(240 & data[i]) >> 4]
        j += 1
        out[j] = toDigits[0x0F & data[i]]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    return "".join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == "encode":
        return encodeHexString(data, lower)
    elif operation == "decode":
        return decodeHex(data)
    else:
        raise ValueError("Unsupported operation")