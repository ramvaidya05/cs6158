class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def to_alphabet(to_lower_case: bool) -> list:
        return Hex.DIGITS_LOWER if to_lower_case else Hex.DIGITS_UPPER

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
    def to_digit(ch_unit: int, index: int) -> int:
        digit = -1
        # Standard ASCII digits
        if 48 <= ch_unit <= 57:
            digit = ch_unit - 48
        # Standard ASCII hex letters (lower)
        elif 97 <= ch_unit <= 102:
            digit = ch_unit - 97 + 10
        # Standard ASCII hex letters (upper)
        elif 65 <= ch_unit <= 70:
            digit = ch_unit - 65 + 10
        # Fullwidth digits 0-9
        elif 65296 <= ch_unit <= 65305:
            digit = ch_unit - 65296
        # Fullwidth hex letters a-f
        elif 65345 <= ch_unit <= 65350:
            digit = ch_unit - 65345 + 10
        # Fullwidth hex letters A-F
        elif 65313 <= ch_unit <= 65318:
            digit = ch_unit - 65313 + 10
        else:
            # Generic decimal digit fallback for Unicode digit blocks
            # Character.digit(ch, 16) handles all Unicode Decimal Number categories
            # This is a simplified block check for common ranges supported by Character.digit
            decimal_bases = [1632, 1776, 1984, 2406, 2534, 2662, 2790, 2918, 3046, 3174, 3302, 3430, 3558, 3664, 3792, 3872, 4160, 4240, 6112, 6160, 6470, 6608, 6784, 6800, 6992, 7088, 7232, 7248, 42528, 43216, 43264, 43472, 43504, 43600, 44016]
            for base in decimal_bases:
                if base <= ch_unit < base + 10:
                    digit = ch_unit - base
                    break

        if digit == -1:
            raise ValueError(f"Illegal hexadecimal character 0x{ch_unit:02X} at index {index}.")
        return digit

    @staticmethod
    def decode_hex(data: str) -> list:
        code_units = Hex._to_code_units(data)
        length = len(code_units)
        if (length & 1) != 0:
            raise ValueError(f"Odd number of characters {length}.")
        
        out_len = length >> 1
        out = [0] * out_len
        
        i = 0
        j = 0
        while j < length:
            f = Hex.to_digit(code_units[j], j) << 4
            j += 1
            f |= Hex.to_digit(code_units[j], j)
            j += 1
            out[i] = f & 0xFF
            i += 1
        return out

    @staticmethod
    def encode_hex(data: list, to_lower_case: bool = True) -> list:
        return Hex.encode_hex_alphabet(data, Hex.to_alphabet(to_lower_case))

    @staticmethod
    def encode_hex_alphabet(data: list, to_digits: list) -> list:
        data_len = len(data)
        out = [''] * (data_len << 1)
        j = 0
        for i in range(data_len):
            b = data[i] & 0xFF
            out[j] = to_digits[(0xF0 & b) >> 4]
            j += 1
            out[j] = to_digits[0x0F & b]
            j += 1
        return out

    @staticmethod
    def encode_hex_string(data: list, to_lower_case: bool = True) -> str:
        return "".join(Hex.encode_hex(data, to_lower_case))

def run(operation, data, lower=True):
    if operation == "encode":
        return Hex.encode_hex_string(data, lower)
    elif operation == "decode":
        return Hex.decode_hex(data)
    raise ValueError(f"Unknown operation: {operation}")