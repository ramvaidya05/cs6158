class CheckDigitException(Exception):
    pass


def _get_java_chars(s: str) -> list[str]:
    b = s.encode('utf-16-be')
    return [chr((b[i] << 8) | b[i + 1]) for i in range(0, len(b), 2)]


class LuhnCheckDigit:
    POSITION_WEIGHT = [2, 1]

    def __init__(self, modulus: int = 10):
        self.modulus = modulus

    def get_modulus(self) -> int:
        return self.modulus

    def is_valid(self, code: str | None) -> bool:
        if code is None or len(code) == 0:
            return False
        try:
            modulus_result = self.calculate_modulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False

    def calculate(self, code: str | None) -> str:
        if code is None or len(code) == 0:
            raise CheckDigitException("Code is missing")
        modulus_result = self.calculate_modulus(code, False)
        char_value = (self.modulus - modulus_result) % self.modulus
        return self.to_check_digit(char_value)

    def calculate_modulus(self, code: str, includes_check_digit: bool) -> int:
        chars = _get_java_chars(code)
        code_len = len(chars)
        total = 0
        for i in range(code_len):
            lth = code_len + (0 if includes_check_digit else 1)
            left_pos = i + 1
            right_pos = lth - i
            char_val = self.to_int(chars[i], left_pos, right_pos)
            total += self.weighted_value(char_val, left_pos, right_pos)
        if total == 0:
            raise CheckDigitException("Invalid code, sum is zero")
        return total % self.modulus

    def weighted_value(self, char_value: int, left_pos: int, right_pos: int) -> int:
        weight = self.POSITION_WEIGHT[right_pos % 2]
        weighted = char_value * weight
        return weighted - 9 if weighted > 9 else weighted

    def to_int(self, ch: str, left_pos: int, right_pos: int) -> int:
        if len(ch) == 1 and ch.isdecimal():
            return int(ch)
        raise CheckDigitException(f"Invalid Character[{left_pos}] = '{ch}'")

    def to_check_digit(self, char_value: int) -> str:
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")


_LUHN = LuhnCheckDigit()


def run(operation: str, data: str | None):
    if operation == "calculate":
        try:
            return _LUHN.calculate(data)
        except CheckDigitException as e:
            raise ValueError(str(e)) from e
    elif operation == "isValid":
        return _LUHN.is_valid(data)
    else:
        raise ValueError(f"Unknown operation: {operation}")
