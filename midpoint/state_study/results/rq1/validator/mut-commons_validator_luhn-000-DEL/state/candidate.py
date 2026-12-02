import unicodedata
from typing import Any

def _is_blank_or_null(code: str | None) -> bool:
    if code is None:
        return True
    # Java String.trim() removes characters <= '\\u0020'
    trimmed = code.strip('\\u0000\\u0001\\u0002\\u0003\\u0004\\u0005\\u0006\\u0007\\u0008\\u0009\\u000a\\u000b\\u000c\\u000d\\u000e\\u000f\\u0010\\u0011\\u0012\\u0013\\u0014\\u0015\\u0016\\u0017\\u0018\\u0019\\u001a\\u001b\\u001c\\u001d\\u001e\\u001f ')
    return len(trimmed) == 0

class CheckDigitException(Exception):
    pass

class AbstractCheckDigit:
    def to_int(self, character: str, left_pos: int, right_pos: int) -> int:
        if '0' <= character <= '9':
            return ord(character) - ord('0')
        # Java's Character.isDigit handles more than just 0-9, 
        # but for Luhn, usually only ASCII digits are valid.
        # Replicating Java Character.isDigit and getNumericValue:
        if unicodedata.category(character) == 'Nd':
            return int(unicodedata.digit(character))
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

class ModulusCheckDigit(AbstractCheckDigit):
    MODULUS_10 = 10
    MODULUS_11 = 11

    def __init__(self, modulus: int = 10):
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
        if _is_blank_or_null(code):
            raise CheckDigitException("Code is missing")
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
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def get_modulus(self) -> int:
        return self.modulus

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

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        raise NotImplementedError()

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
    try:
        if operation == 'calculate':
            return luhn.calculate(data)
        elif operation == 'isValid':
            return luhn.is_valid(data)
        else:
            raise ValueError(f"Unknown operation: {operation}")
    except CheckDigitException:
        raise ValueError("CheckDigitException")