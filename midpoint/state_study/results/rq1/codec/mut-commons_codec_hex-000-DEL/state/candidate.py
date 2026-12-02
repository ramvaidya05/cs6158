class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def _to_code_units(data: str) -> list:
        """Helper to convert Python string to UTF-16 code units (char[] behavior)."""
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
    def to_digit(ch_unit: int, index: int) -> int:
        # Mimic Java Character.digit(int, int) for radix 16
        # Standard ASCII digits
        if 48 <= ch_unit <= 57:
            return ch_unit - 48
        # Standard ASCII letters
        if 97 <= ch_unit <= 102:
            return ch_unit - 97 + 10
        if 65 <= ch_unit <= 70:
            return ch_unit - 65 + 10
        # Fullwidth digits (U+FF10-U+FF19)
        if 65296 <= ch_unit <= 65305:
            return ch_unit - 65296
        # Fullwidth letters (U+FF41-U+FF46, U+FF21-U+FF26)
        if 65345 <= ch_unit <= 65350:
            return ch_unit - 65345 + 10
        if 65313 <= ch_unit <= 65318:
            return ch_unit - 65313 + 10

        # Unicode decimal digits (Nd category) - exhaustive list of decimal ranges
        _DECIMAL_BASES = (1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016)
        for base in _DECIMAL_BASES:
            if base <= ch_unit < base + 10:
                return ch_unit - base

        raise ValueError(f"Illegal hexadecimal character 0x{ch_unit:02X} at index {index}.")

    @staticmethod
    def decode_hex(data: str) -> list:
        char_array = Hex._to_code_units(data)
        length = len(char_array)
        if (length & 1) != 0:
            raise ValueError(f"Odd number of characters {length}.")
        out = [0] * (length >> 1)
        j = 0
        for i in range(len(out)):
            f = Hex.to_digit(char_array[j], j) << 4
            j += 1
            f |= Hex.to_digit(char_array[j], j)
            j += 1
            out[i] = f & 0xFF
        return out

    @staticmethod
    def to_alphabet(to_lower: bool) -> list:
        return Hex.DIGITS_LOWER if to_lower else Hex.DIGITS_UPPER

    @staticmethod
    def encode_hex(data: list, to_lower: bool) -> list:
        to_digits = Hex.to_alphabet(to_lower)
        data_len = len(data)
        out = [''] * (data_len << 1)
        j = 0
        for i in range(data_len):
            byte_val = data[i] & 0xFF
            out[j] = to_digits[(0xF0 & byte_val) >> 4]
            j += 1
            out[j] = to_digits[0x0F & byte_val]
            j += 1
        return out

    @staticmethod
    def encode_hex_string(data: list, to_lower: bool = True) -> str:
        return "".join(Hex.encode_hex(data, to_lower))

def run(operation: str, data, lower: bool = True):
    if operation == "encode":
        return Hex.encode_hex_string(data, to_lower=lower)
    elif operation == "decode":
        return Hex.decode_hex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")