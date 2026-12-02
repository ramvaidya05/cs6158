import unicodedata
from typing import Any

def _is_blank_or_null(code: str | None) -> bool:
    if code is None:
        return True
    return code.strip() == ''

def _to_utf16_chars(code: str) -> list[str]:
    # Java String length and charAt work on UTF-16 code units.
    # Python strings use code points; we convert to UTF-16-BE to simulate code unit access.
    raw_bytes = code.encode('utf-16-be')
    return [chr(int.from_bytes(raw_bytes[i:i+2], 'big')) for i in range(0, len(raw_bytes), 2)]

class CheckDigitException(Exception):
    pass

class ModulusCheckDigit:
    MODULUS_10 = 10
    
    def __init__(self, modulus: int = MODULUS_10):
        self.modulus = modulus

    def calculate(self, code: str | None) -> str:
        if _is_blank_or_null(code):
            raise ValueError("Code is missing")
        try:
            modulus_result = self.calculate_modulus(code, False)
            char_value = (self.modulus - modulus_result) % self.modulus
            return self.to_check_digit(char_value)
        except CheckDigitException as e:
            raise ValueError(str(e))

    def calculate_modulus(self, code: str, includes_check_digit: bool) -> int:
        total = 0
        chars = _to_utf16_chars(code)
        length = len(chars)
        lth = length + (0 if includes_check_digit else 1)
        for i in range(length):
            left_pos = i + 1
            right_pos = lth - i
            char_value = self.to_int(chars[i], left_pos, right_pos)
            total += self.weighted_value(char_value, left_pos, right_pos)
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def is_valid(self, code: str | None) -> bool:
        if _is_blank_or_null(code):
            return False
        try:
            modulus_result = self.calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

    def to_check_digit(self, char_value: int) -> str:
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")

    def to_int(self, character: str, left_pos: int, right_pos: int) -> int:
        if character.isdigit():
            # Character.getNumericValue in Java returns decimal value for digits
            return int(unicodedata.digit(character))
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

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
    luhn = LuhnCheckDigit()
    if operation == 'calculate':
        return luhn.calculate(data)
    elif operation == 'isValid':
        return luhn.is_valid(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")