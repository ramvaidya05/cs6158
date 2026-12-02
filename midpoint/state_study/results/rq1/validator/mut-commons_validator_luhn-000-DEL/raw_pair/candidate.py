import unicodedata
from typing import Any

class CheckDigitException(Exception):
    """Custom exception for check digit errors."""
    pass

class GenericValidator:
    @staticmethod
    def is_blank_or_null(code: str | None) -> bool:
        if code is None:
            return True
        # Java's trim() removes characters <= '\u0020'
        trimmed = code.strip(' \t\n\r\f\v\u0000\u0001\u0002\u0003\u0004\u0005\u0006\u0007\u0008\u000b\u000e\u000f\u0010\u0011\u0012\u0013\u0014\u0015\u0016\u0017\u0018\u0019\u001a\u001b\u001c\u001d\u001e\u001f')
        return len(trimmed) == 0

def _java_get_numeric_value(character: str) -> int:
    """Emulates java.lang.Character.getNumericValue() for digits 0-9."""
    if '0' <= character <= '9':
        return ord(character) - ord('0')
    # Extended numeric values for unicode digits if necessary
    if unicodedata.category(character) == 'Nd':
        return int(unicodedata.decimal(character))
    return -1

class ModulusCheckDigit:
    MODULUS_10 = 10
    
    def __init__(self, modulus: int = MODULUS_10):
        self.modulus = modulus

    @staticmethod
    def sum_digits(number: int) -> int:
        total = 0
        todo = number
        while todo > 0:
            total += todo % 10
            todo //= 10
        return total

    def calculate(self, code: str | None) -> str:
        if GenericValidator.is_blank_or_null(code):
            raise ValueError("Code is missing")
        try:
            modulus_result = self.calculate_modulus(code, False)
            char_value = (self.modulus - modulus_result) % self.modulus
            return self.to_check_digit(char_value)
        except CheckDigitException as e:
            raise ValueError(str(e))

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
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def is_valid(self, code: str | None) -> bool:
        if GenericValidator.is_blank_or_null(code):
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
            return _java_get_numeric_value(character)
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
    checker = LuhnCheckDigit()
    if operation == "calculate":
        return checker.calculate(data)
    elif operation == "isValid":
        return checker.is_valid(data)
    return None