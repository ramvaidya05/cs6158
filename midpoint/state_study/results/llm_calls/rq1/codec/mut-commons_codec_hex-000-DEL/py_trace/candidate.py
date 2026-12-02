class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']
    _DECIMAL_BASES = (48, 1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016, 65296)

    @staticmethod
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

    @staticmethod
    def _character_digit_radix_16(cu: int) -> int:
        if 48 <= cu <= 57: return cu - 48
        if 97 <= cu <= 102: return cu - 97 + 10
        if 65 <= cu <= 70: return cu - 65 + 10
        if 65296 <= cu <= 65305: return cu - 65296
        if 65345 <= cu <= 65350: return cu - 65345 + 10
        if 65313 <= cu <= 65318: return cu - 65313 + 10
        for base in Hex._DECIMAL_BASES:
            if base <= cu < base + 10: return cu - base
        return -1

    @staticmethod
    def to_digit(cu: int, index: int) -> int:
        digit = Hex._character_digit_radix_16(cu)
        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{cu:02X} at index {index}.")
        return digit

    @staticmethod
    def decode_hex(data: str) -> list:
        units = Hex._to_code_units(data)
        length = len(units)
        if (length & 1) != 0:
            raise ValueError(f"Odd number of characters {length}.")
        out = [0] * (length >> 1)
        j = 0
        for i in range(len(out)):
            f = Hex.to_digit(units[j], j) << 4
            j += 1
            f |= Hex.to_digit(units[j], j)
            j += 1
            out[i] = f & 0xFF
        return out

    @staticmethod
    def encode_hex(data: list, to_lower: bool = True) -> list:
        digits = Hex.DIGITS_LOWER if to_lower else Hex.DIGITS_UPPER
        out = [None] * (len(data) << 1)
        for i, b in enumerate(data):
            b_val = b & 0xFF
            out[i * 2] = digits[(0xF0 & b_val) >> 4]
            out[i * 2 + 1] = digits[0x0F & b_val]
        return out

    @staticmethod
    def encode_hex_string(data: list, to_lower: bool = True) -> str:
        return "".join(Hex.encode_hex(data, to_lower))

def run(operation, data, lower=True):
    if operation == "encode":
        return Hex.encode_hex_string(data, to_lower=lower)
    elif operation == "decode":
        return Hex.decode_hex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")