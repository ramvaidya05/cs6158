DIGITS_LOWER = [\u00270\u0027, \u00271\u0027, \u00272\u0027, \u00273\u0027, \u00274\u0027, \u00275\u0027, \u00276\u0027, \u00277\u0027, \u00278\u0027, \u00279\u0027, \u0027a\u0027, \u0027b\u0027, \u0027c\u0027, \u0027d\u0027, \u0027e\u0027, \u0027f\u0027]
DIGITS_UPPER = [\u00270\u0027, \u00271\u0027, \u00272\u0027, \u00273\u0027, \u00274\u0027, \u00275\u0027, \u00276\u0027, \u00277\u0027, \u00278\u0027, \u00279\u0027, \u0027A\u0027, \u0027B\u0027, \u0027C\u0027, \u0027D\u0027, \u0027E\u0027, \u0027F\u0027]

class Hex:
    @staticmethod
    def toDigit(ch, index):
        digit = ord(ch)
        val = -1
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
        if val == -1:
            raise ValueError(f\"Illegal hexadecimal character 0x{ord(ch) & 255:02X} at index {index}.\")
        return val

    @staticmethod
    def decodeHex(data):
        if isinstance(data, str):
            data_chars = list(data)
        else:
            data_chars = [chr(b) for b in data]
        len_data = len(data_chars)
        if (len_data & 1) != 0:
            raise ValueError(f\"Odd number of characters {len_data}.\")
        outLen = len_data >> 1
        out = bytearray(outLen)
        i = 0
        j = 0
        while j < len_data:
            f = Hex.toDigit(data_chars[j], j) << 4
            j += 1
            f |= Hex.toDigit(data_chars[j], j)
            j += 1
            out[i] = f & 255
            i += 1
        return list(out)

    @staticmethod
    def encodeHex(data, toLowerCase=True):
        toDigits = DIGITS_LOWER if toLowerCase else DIGITS_UPPER
        dataLength = len(data)
        out = [\"\"] * (dataLength << 1)
        j = 0
        for i in range(dataLength):
            b = data[i] & 255
            out[j] = toDigits[(240 & b) >> 4]
            j += 1
            out[j] = toDigits[0x0F & b]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data, toLowerCase=True):
        return \"\".join(Hex.encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == \"encode\":
        return Hex.encodeHexString(data, lower)
    elif operation == \"decode\":
        return Hex.decodeHex(data)
    else:
        raise ValueError(f\"Unsupported operation: {operation}\")
