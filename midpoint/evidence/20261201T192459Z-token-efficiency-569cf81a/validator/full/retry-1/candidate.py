import unicodedata

class CheckDigitException(Exception):
    pass

def is_blank_or_null(value):
    return value is None or len(value.strip()) == 0

class LuhnCheckDigit:
    def __init__(self):
        self.modulus = 10

    def _weighted_value(self, char_value, left_pos, right_pos):
        # POSITION_WEIGHT is {2, 1}. rightPos % 2 == 1 -> index 1 -> weight 1. rightPos % 2 == 0 -> index 0 -> weight 2.
        weight = 2 if (right_pos % 2 == 0) else 1
        weighted_val = char_value * weight
        return (weighted_val - 9) if (weighted_val > 9) else weighted_val

    def _to_int(self, character, left_pos, right_pos):
        # Mimic Java Character.isDigit(char) and Character.getNumericValue(char)
        # Java's Character.isDigit handles Unicode digits, and getNumericValue converts them.
        if unicodedata.category(character) == 'Nd':
            return int(unicodedata.numeric(character))
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

    def _to_check_digit(self, char_value):
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value = {char_value}")

    def _calculate_modulus(self, code, includes_check_digit):
        total = 0
        # Java: lth = code.length() + (includesCheckDigit ? 0 : 1);
        lth = len(code) + (0 if includes_check_digit else 1)
        
        for i, char in enumerate(code):
            left_pos = i + 1
            right_pos = lth - i
            char_value = self._to_int(char, left_pos, right_pos)
            total += self._weighted_value(char_value, left_pos, right_pos)
            
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def calculate(self, code):
        if is_blank_or_null(code):
            raise CheckDigitException("Code is missing")
        modulus_result = self._calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self._to_check_digit(char_value)

    def is_valid(self, code):
        if is_blank_or_null(code):
            return False
        try:
            modulus_result = self._calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

_luhn_instance = LuhnCheckDigit()

def run(operation, data):
    if operation == 'calculate':
        return _luhn_instance.calculate(data)
    elif operation == 'isValid':
        return _luhn_instance.is_valid(data)
    raise ValueError(f"Unknown operation: {operation}")