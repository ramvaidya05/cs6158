import unicodedata

class CheckDigitException(Exception):
    pass

def is_blank_or_null(code):
    if code is None:
        return True
    return len(code.strip()) == 0

class ModulusCheckDigit:
    def __init__(self, modulus=10):
        self.modulus = modulus

    def to_int(self, char, left_pos, right_pos):
        # Mimicking Java's Character.getNumericValue logic which handles digit unicode characters
        # Java's Character.isDigit() checks if the char is a digit, then getNumericValue converts it.
        # This handles characters like '１' (FULLWIDTH DIGIT ONE) correctly.
        try:
            val = unicodedata.numeric(char)
            if val >= 0 and val <= 9:
                return int(val)
        except (ValueError, TypeError):
            pass
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{char}'")

    def to_check_digit(self, char_value):
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value = {char_value}")

    def weighted_value(self, char_value, left_pos, right_pos):
        raise NotImplementedError()

    def calculate_modulus(self, code, includes_check_digit):
        total = 0
        lth = len(code) + (0 if includes_check_digit else 1)
        for i, char in enumerate(code):
            left_pos = i + 1
            right_pos = lth - i
            char_value = self.to_int(char, left_pos, right_pos)
            total += self.weighted_value(char_value, left_pos, right_pos)
        
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def calculate(self, code):
        if is_blank_or_null(code):
            raise CheckDigitException("Code is missing")
        modulus_result = self.calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self.to_check_digit(char_value)

    def is_valid(self, code):
        if is_blank_or_null(code):
            return False
        try:
            modulus_result = self.calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

class LuhnCheckDigit(ModulusCheckDigit):
    POSITION_WEIGHT = [2, 1]

    def __init__(self):
        super().__init__(10)

    def weighted_value(self, char_value, left_pos, right_pos):
        # Logic: weight = POSITION_WEIGHT[right_pos % 2]
        weight = self.POSITION_WEIGHT[right_pos % 2]
        weighted_val = char_value * weight
        return (weighted_val - 9) if weighted_val > 9 else weighted_val

_luhn_instance = LuhnCheckDigit()

def run(operation, data):
    if operation == 'calculate':
        try:
            return _luhn_instance.calculate(data)
        except CheckDigitException as e:
            raise ValueError(str(e))
    elif operation == 'isValid':
        return _luhn_instance.is_valid(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")