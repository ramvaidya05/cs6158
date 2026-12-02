import unicodedata
from typing import Any

def _is_blank_or_null(code: str | None) -> bool:
    if code is None:
        return True
    return len(code.strip()) == 0

def _to_utf16_chars(code: str) -> list[str]:
    # Faithful representation of Java's 16-bit char array
    result = []
    for char in code:
        if ord(char) > 0xFFFF:
            # Handle surrogate pairs if they appear in input string
            encoded = char.encode('utf-16-be')
            result.append(chr((encoded[0] << 8) | encoded[1]))
            result.append(chr((encoded[2] << 8) | encoded[3]))
        else:
            result.append(char)
    return result

class CheckDigitException(Exception):
    pass

class AbstractCheckDigit:
    def calculate(self, code: str) -> str:
        raise NotImplementedError

    def isValid(self, code: str) -> bool:
        raise NotImplementedError

class ModulusCheckDigit(AbstractCheckDigit):
    MODULUS_10 = 10
    MODULUS_11 = 11

    def __init__(self, modulus: int = 10):
        self.modulus = modulus

    @staticmethod
    def sumDigits(number: int) -> int:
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

    def getModulus(self) -> int:
        return self.modulus

    def isValid(self, code: str | None) -> bool:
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
            return int(unicodedata.digit(character))
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        raise NotImplementedError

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
    try:
        if operation == "calculate":
            return checker.calculate(data)
        elif operation == "isValid":
            return checker.isValid(data)
    except CheckDigitException as e:
        raise ValueError(str(e)) from e
    return None