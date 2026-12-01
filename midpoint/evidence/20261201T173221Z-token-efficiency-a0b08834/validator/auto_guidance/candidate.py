import unicodedata

class CheckDigitException(Exception):
    pass

def is_blank_or_null(s):
    return s is None or len(s.strip()) == 0

def to_int(character, left_pos):
    if '0' <= character <= '9':
        return int(character)
    # Java Character.getNumericValue handles certain other characters, but for Luhn, 
    # we expect digits only. Simulating basic Character.isDigit check.
    if unicodedata.digit(character, None) is not None:
        return unicodedata.digit(character)
    raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

class LuhnCheckDigit:
    def __init__(self):
        self.modulus = 10
        self._position_weight = [2, 1]

    def _weighted_value(self, char_value, left_pos, right_pos):
        weight = self._position_weight[right_pos % 2]
        weighted_val = char_value * weight
        return (weighted_val - 9) if weighted_val > 9 else weighted_val

    def calculate(self, code):
        if is_blank_or_null(code):
            raise CheckDigitException("Code is missing")
        modulus_result = self._calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")

    def is_valid(self, code):
        if is_blank_or_null(code):
            return False
        try:
            modulus_result = self._calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

    def _calculate_modulus(self, code, includes_check_digit):
        total = 0
        lth = len(code) + (0 if includes_check_digit else 1)
        for i, char in enumerate(code):
            left_pos = i + 1
            right_pos = lth - i
            char_val = to_int(char, left_pos)
            total += self._weighted_value(char_val, left_pos, right_pos)
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

_instance = LuhnCheckDigit()

def run(operation, data):
    if operation == "calculate":
        return _instance.calculate(data)
    if operation == "isValid":
        return _instance.is_valid(data)
    raise ValueError(f"Unknown operation: {operation}")