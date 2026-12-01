class CheckDigitException(Exception): pass

class ModulusCheckDigit:
    def __init__(self, modulus=10):
        self.modulus = modulus

    @staticmethod
    def sum_digits(number):
        total = 0
        todo = number
        while todo > 0:
            total += todo % 10
            todo //= 10
        return total

    def calculate(self, code):
        if not code or not code.strip():
            raise ValueError("Code is missing")
        modulus_result = self.calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self.to_check_digit(char_value)

    def is_valid(self, code):
        if not code or not code.strip():
            return False
        try:
            return self.calculate_modulus(code, True) == 0
        except ValueError:
            return False

    def calculate_modulus(self, code, includes_check_digit):
        total = 0
        lth = len(code) + (0 if includes_check_digit else 1)
        for i, char in enumerate(code):
            left_pos = i + 1
            right_pos = lth - i
            char_val = self.to_int(char, left_pos, right_pos)
            total += self.weighted_value(char_val, left_pos, right_pos)
        if total == 0:
            raise ValueError("Invalid code, sum is zero")
        return total % self.modulus

    def to_check_digit(self, char_value):
        if 0 <= char_value <= 9:
            return str(char_value)
        raise ValueError(f"Invalid Check Digit Value = {char_value}")

    def to_int(self, character, left_pos, right_pos):
        if character.isdigit():
            return int(character)
        raise ValueError(f"Invalid Character[{left_pos}] = '{character}'")

    def weighted_value(self, char_value, left_pos, right_pos):
        raise NotImplementedError("Subclasses must implement weighted_value")

class LuhnCheckDigit(ModulusCheckDigit):
    def __init__(self):
        super().__init__(modulus=10)
        self._position_weight = [2, 1]

    def weighted_value(self, char_value, left_pos, right_pos):
        weight = self._position_weight[right_pos % 2]
        weighted = char_value * weight
        return weighted - 9 if weighted > 9 else weighted

def run(operation, data):
    luhn = LuhnCheckDigit()
    if operation == "calculate":
        return luhn.calculate(data)
    elif operation == "isValid":
        return luhn.is_valid(data)
    raise ValueError(f"Unknown operation: {operation}")