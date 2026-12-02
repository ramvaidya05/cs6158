import unicodedata
from typing import Any

def _java_decimal_portable(character: str) -> int:
    """Simulates Java's Character.getNumericValue for digits 0-9 across different blocks."""
    val = ord(character)
    # Character.isDigit() and getNumericValue() for basic digits
    if '0' <= character <= '9':
        return val - 48
    # Extended check for other unicode digits (Nd category)
    if unicodedata.category(character) == 'Nd':
        return int(character)
    return -1

def _is_blank_or_null(code: str | None) -> bool:
    """Port of GenericValidator.isBlankOrNull using Java trim() logic."""
    if code is None:
        return True
    # Java trim() removes characters <= '\u0020'
    trimmed = code.strip('\u0000\u0001\u0002\u0003\u0004\u0005\u0006\u0007\u0008\u0009\u000a\u000b\u000c\u000d\u000e\u000f\u0010\u0011\u0012\u0013\u0014\u0015\u0016\u0017\u0018\u0019\u001a\u001b\u001c\u001d\u001e\u001f\u0020')
    return len(trimmed) == 0

class ModulusCheckDigit:
    MODULUS_10 = 10

    def __init__(self, modulus: int = 10):
        self.modulus = modulus

    def calculate(self, code: str | None) -> str:
        if _is_blank_or_null(code):
            raise ValueError("Code is missing")
        modulus_result = self.calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self.to_check_digit(char_value)

    def calculate_modulus(self, code: str, includes_check_digit: bool) -> int:
        total = 0
        code_len = len(code)
        lth = code_len + (0 if includes_check_digit else 1)
        for i in range(code_len):
            left_pos = i + 1
            right_pos = lth - i
            char_value = self.to_int(code[i], left_pos, right_pos)
            total += self.weighted_value(char_value, left_pos, right_pos)
        if total == 0:
            raise ValueError("Invalid code, sum is zero")
        return total % self.modulus

    def is_valid(self, code: str | None) -> bool:
        if _is_blank_or_null(code):
            return false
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
        if character.isdigit() or unicodedata.category(character) == 'Nd':
            return _java_decimal_portable(character)
        raise ValueError(f"Invalid Character[{left_pos}] = '{character}'")

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        raise NotImplementedError("Subclasses must implement weighted_value")

class LuhnCheckDigit(ModulusCheckDigit):
    POSITION_WEIGHT = [2, 1]

    def __init__(self):
        super().__init__(self.MODULUS_10)

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        # right_pos is 1-indexed from the right
        weight = self.POSITION_WEIGHT[right_pos % 2]
        weighted_value = char_value * weight
        return weighted_value - 9 if weighted_value > 9 else weighted_value

def run(operation: str, data: str | None) -> Any:
    luhn = LuhnCheckDigit()
    if operation == 'calculate':
        return luhn.calculate(data)
    elif operation == 'isValid':
        return luhn.is_valid(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")