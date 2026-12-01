class CheckDigitException(Exception):
    def __init__(self, msg=None, cause=None):
        super().__init__(msg)
        self.msg = msg
        self.cause = cause


class ModulusCheckDigit:
    def __init__(self, modulus):
        self._modulus = modulus

    def get_modulus(self):
        return self._modulus

    def is_valid(self, code):
        if code is None or len(code) == 0:
            return False
        try:
            modulus_result = self._calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

    def calculate(self, code):
        if code is None or len(code) == 0:
            raise CheckDigitException("Code is missing")
        modulus_result = self._calculate_modulus(code, False)
        char_value = (self._modulus - modulus_result) % self._modulus
        return self._to_check_digit(char_value)

    def _calculate_modulus(self, code, includes_check_digit):
        total = 0
        for i, char in enumerate(code):
            lth = len(code) + (0 if includes_check_digit else 1)
            left_pos = i + 1
            right_pos = lth - i
            char_value = self._to_int(char, left_pos, right_pos)
            total += self._weighted_value(char_value, left_pos, right_pos)
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self._modulus

    def _weighted_value(self, char_value, left_pos, right_pos):
        raise NotImplementedError()

    def _to_int(self, character, left_pos, right_pos):
        if character.isdigit():
            return int(character)
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

    def _to_check_digit(self, char_value):
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")

    @staticmethod
    def sum_digits(number):
        total = 0
        todo = number
        while todo > 0:
            total += todo % 10
            todo = todo // 10
        return total


class LuhnCheckDigit(ModulusCheckDigit):
    POSITION_WEIGHT = [2, 1]

    def __init__(self):
        super().__init__(10)

    def _weighted_value(self, char_value, left_pos, right_pos):
        weight = self.POSITION_WEIGHT[right_pos % 2]
        weighted_value = char_value * weight
        return weighted_value - 9 if weighted_value > 9 else weighted_value


LUHN_CHECK_DIGIT = LuhnCheckDigit()


def calculate(code):
    return LUHN_CHECK_DIGIT.calculate(code)


def is_valid(code):
    return LUHN_CHECK_DIGIT.is_valid(code)
