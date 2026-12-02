import unicodedata

class Hex:
    DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
    DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

    @staticmethod
    def to_alphabet(to_lower_case: bool):
        return Hex.DIGITS_LOWER if to_lower_case else Hex.DIGITS_UPPER

    @staticmethod
    def to_digit(ch: str, index: int) -> int:
        # Java's Character.digit(ch, 16) handles decimal digits and A-F in both cases
        # as well as full-width variants and other Unicode decimal digits.
        # Since GraalPy might lack unicodedata.digit, we simulate the standard radix-16 behavior.
        cp = ord(ch)
        digit = -1
        # Standard ASCII
        if 48 <= cp <= 57:
            digit = cp - 48
        elif 97 <= cp <= 102:
            digit = cp - 97 + 10
        elif 65 <= cp <= 70:
            digit = cp - 65 + 10
        # Full-width
        elif 65296 <= cp <= 65305:
            digit = cp - 65296
        elif 65345 <= cp <= 65350:
            digit = cp - 65345 + 10
        elif 65313 <= cp <= 65318:
            digit = cp - 65313 + 10
        else:
            # General Unicode decimal digits
            try:
                category = unicodedata.category(ch)
                if category == 'Nd':
                    digit = unicodedata.digit(ch)
            except (ImportError, ValueError, AttributeError):
                pass

        if digit == -1 or digit >= 16:
            # Match Java: ch & 0xFF format for the exception message in Hex.java
            raise ValueError(f"Illegal hexadecimal character 0x{cp & 0xFF:02X} at index {index}.")
        return digit

    @staticmethod
    def decode_hex(data: str) -> list:
        chars = list(data)
        length = len(chars)
        if (length & 1) != 0:
            raise ValueError(f"Odd number of characters {length:d}.")
        
        out = [0] * (length >> 1)
        j = 0
        for i in range(len(out)):
            f = Hex.to_digit(chars[j], j) << 4
            j += 1
            f |= Hex.to_digit(chars[j], j)
            j += 1
            out[i] = f & 0xFF
        return out

    @staticmethod
    def encode_hex(data: list, to_lower_case: bool = True) -> list:
        return Hex._encode_hex_internal(data, Hex.to_alphabet(to_lower_case))

    @staticmethod
    def _encode_hex_internal(data: list, to_digits: list) -> list:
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

def run(operation: str, data, lower: bool = True):
    if operation == 'encode':
        # data is list of unsigned bytes
        return Hex.encode_hex_string(data, to_lower_case=lower)
    elif operation == 'decode':
        # data is string
        return Hex.decode_hex(data)
    else:
        raise ValueError(f"Unsupported operation: {operation}")