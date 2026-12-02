class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def _to_code_units(data: str) -> list:
        units = []
        for ch in data:
            cp = ord(ch)
            if cp <= 0xFFFF:
                units.append(cp)
            else:
                cp -= 0x10000
                units.append(0xD800 + (cp >> 10))
                units.append(0xDC00 + (cp & 0x3FF))
        return units

    @staticmethod
    def _character_digit(cu: int, radix: int) -> int:
        # Radix is fixed at 16 in this context
        if 48 <= cu <= 57: # 0-9
            return cu - 48
        if 97 <= cu <= 102: # a-f
            return cu - 97 + 10
        if 65 <= cu <= 70: # A-F
            return cu - 65 + 10
        if 65296 <= cu <= 65305: # Fullwidth 0-9
            return cu - 65296
        if 65345 <= cu <= 65350: # Fullwidth a-f
            return cu - 65345 + 10
        if 65313 <= cu <= 65318: # Fullwidth A-F
            return cu - 65313 + 10
        # Extended decimal digits coverage (java.lang.Character.digit logic)
        bases = (1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016)
        for b in bases:
            if b <= cu < b + 10:
                return cu - b
        return -1

    @staticmethod
    def toDigit(ch_cu: int, index: int) -> int:
        digit = Hex._character_digit(ch_cu, 16)
        if digit == -1:
            # Consistent with DecoderException message
            raise ValueError(f"Illegal hexadecimal character 0x{ch_cu:02X} at index {index}.")
        return digit

    @staticmethod
    def decodeHex(data: str) -> list:
        code_units = Hex._to_code_units(data)
        length = len(code_units)
        if (length & 1) != 0:
            raise ValueError(f"Odd number of characters {length}.")
        
        out_len = length >> 1
        out = [0] * out_len
        j = 0
        for i in range(out_len):
            f = Hex.toDigit(code_units[j], j) << 4
            j += 1
            f |= Hex.toDigit(code_units[j], j)
            j += 1
            out[i] = f & 0xFF
        return out

    @staticmethod
    def toAlphabet(toLowerCase: bool) -> list:
        return Hex.DIGITS_LOWER if toLowerCase else Hex.DIGITS_UPPER

    @staticmethod
    def encodeHex(data: list, toLowerCase: bool = True) -> list:
        toDigits = Hex.toAlphabet(toLowerCase)
        dataLen = len(data)
        out = [''] * (dataLen << 1)
        j = 0
        for i in range(dataLen):
            b = data[i] & 0xFF
            out[j] = toDigits[(0xF0 & b) >> 4]
            j += 1
            out[j] = toDigits[0x0F & b]
            j += 1
        return out

    @staticmethod
    def encodeHexString(data: list, toLowerCase: bool = True) -> str:
        return "".join(Hex.encodeHex(data, toLowerCase))

def run(operation: str, data, lower: bool = True):
    if operation == 'encode':
        return Hex.encodeHexString(data, lower)
    elif operation == 'decode':
        return Hex.decodeHex(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")