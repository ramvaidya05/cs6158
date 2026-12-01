class CheckDigitException(Exception):
    pass

class LuhnCheckDigit:
    def __init__(self):
        self.modulus = 10
        self._position_weight = [2, 1]

    @staticmethod
    def _is_blank_or_null(code):
        return code is None or not code.strip()

    def _to_int(self, character, left_pos, right_pos):
        if '0' <= character <= '9':
            return ord(character) - ord('0')
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

    def _to_check_digit(self, char_value):
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value = {char_value}")

    def _weighted_value(self, char_value, left_pos, right_pos):
        weight = self._position_weight[right_pos % 2]
        weighted_val = char_value * weight
        return weighted_val - 9 if weighted_val > 9 else weighted_val

    def _calculate_modulus(self, code, includes_check_digit):
        total = 0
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
        if self._is_blank_or_null(code):
            raise CheckDigitException("Code is missing")
        modulus_result = self._calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self._to_check_digit(char_value)

    def is_valid(self, code):
        if self._is_blank_or_null(code):
            return False
        try:
            return self._calculate_modulus(code, True) == 0
        except CheckDigitException:
            return False

_LUHN_INSTANCE = LuhnCheckDigit()

def run(operation, data):
    if operation == "calculate":
        return _LUHN_INSTANCE.calculate(data)
    elif operation == "isValid":
        return _LUHN_INSTANCE.is_valid(data)
    raise ValueError(f"Unknown operation: {operation}")