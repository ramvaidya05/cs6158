import unicodedata
from typing import Any


def _to_utf16_chars(code: str) -> list[str]:
    """Simulates Java's char array (UTF-16) from a string."""
    res = []
    for c in code:
        encoded = c.encode('utf-16-be')
        for i in range(0, len(encoded), 2):
            res.append(chr(int.from_bytes(encoded[i:i+2], 'big')))
    return res


def _is_blank_or_null(code: str | None) -> bool:
    """Java GenericValidator.isBlankOrNull: null or trim().length() == 0."""
    if code is None:
        return True
    return len(code.strip()) == 0


def _java_get_numeric_value(character: str) -> int:
    """Simulates Java Character.getNumericValue() for digits 0-9."""
    if '0' <= character <= '9':
        return ord(character) - ord('0')
    # Extended mapping for Unicode digits
    try:
        val = unicodedata.digit(character)
        return val
    except (ValueError, TypeError):
        return -1


class ModulusCheckDigit:
    MODULUS_10 = 10

    def __init__(self, modulus: int = MODULUS_10):
        self.modulus = modulus

    def calculate(self, code: str | None) -> str:
        if _is_blank_or_null(code):
            raise ValueError("Code is missing")
        modulus_result = self.calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self.to_check_digit(char_value)

    def calculate_modulus(self, code: str, includes_check_digit: bool) -> int:
        total = 0
        chars = _to_utf16_chars(code)
        lth_val = len(chars) + (0 if includes_check_digit else 1)
        for i in range(len(chars)):
            left_pos = i + 1
            right_pos = lth_val - i
            char_val = self.to_int(chars[i], left_pos, right_pos)
            total += self.weighted_value(char_val, left_pos, right_pos)
        if total == 0:
            raise ValueError("Invalid code, sum is zero")
        return total % self.modulus

    def is_valid(self, code: str | None) -> bool:
        if _is_blank_or_null(code):
            return False
        try:
            modulus_result = self.calculate_modulus(code, True)
            return modulus_result == 0
        except ValueError:
            return False

    def to_check_digit(self, char_value: int) -> str:
        if 0 <= char_value <= 9:
            return str(char_value)
        raise ValueError(f"Invalid Check Digit Value ={char_value}")

    def to_int(self, character: str, left_pos: int, right_pos: int) -> int:
        if character.isdigit():
            return _java_get_numeric_value(character)
        raise ValueError(f"Invalid Character[{left_pos}] = '{character}'")

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        raise NotImplementedError("Subclasses must implement weighted_value")


class LuhnCheckDigit(ModulusCheckDigit):
    POSITION_WEIGHT = [2, 1]

    def __init__(self):
        super().__init__(self.MODULUS_10)

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        weight = self.POSITION_WEIGHT[right_pos % 2]
        weighted_val = char_value * weight
        return weighted_val - 9 if weighted_val > 9 else weighted_val


def run(operation: str, data: str | None) -> Any:
    validator = LuhnCheckDigit()
    if operation == "calculate":
        return validator.calculate(data)
    elif operation == "isValid":
        return validator.is_valid(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")