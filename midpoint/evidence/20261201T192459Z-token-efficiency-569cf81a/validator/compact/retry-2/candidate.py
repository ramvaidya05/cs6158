import unicodedata

class CheckDigitException(Exception):
    pass

def _is_java_digit(char):
    # Java's char is a 16-bit UTF-16 code unit.
    # Character.isDigit() in Java (when called with a char) returns true only for
    # BMP characters that are digits.
    # Specifically, it excludes supplementary characters (like 𝟙).
    # Python strings are Unicode. If a character has a codepoint >= 0x10000,
    # it cannot be a Java char.
    if ord(char) >= 0x10000:
        return False
    return unicodedata.category(char) == 'Nd'

def _get_numeric_value(char):
    # Character.getNumericValue() works for digits 0-9. 
    # We verify it matches digit category to mimic Java's strict digit check.
    if _is_java_digit(char):
        return int(char)
    return -1

def is_blank_or_null(code):
    return code is None or len(code.strip()) == 0

def to_int(character, left_pos):
    val = _get_numeric_value(character)
    if val >= 0:
        return val
    raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

def weighted_value(char_value, right_pos):
    position_weight = [2, 1]
    weight = position_weight[right_pos % 2]
    weighted_val = char_value * weight
    return weighted_val - 9 if weighted_val > 9 else weighted_val

def calculate_modulus(code, includes_check_digit):
    modulus = 10
    total = 0
    # Java String.length() counts 16-bit code units.
    # We must ensure we iterate correctly if supplementary chars existed (though rejected by is_digit).
    # For this implementation, we assume strings are composed of BMP characters per Java char logic.
    lth = len(code) + (0 if includes_check_digit else 1)
    for i, char in enumerate(code):
        left_pos = i + 1
        right_pos = lth - i
        char_value = to_int(char, left_pos)
        total += weighted_value(char_value, right_pos)
    if total == 0:
        raise CheckDigitException("Invalid code, sum is zero")
    return total % modulus

def calculate(code):
    if is_blank_or_null(code):
        raise CheckDigitException("Code is missing")
    modulus_result = calculate_modulus(code, False)
    modulus = 10
    char_value = (modulus - modulus_result) % modulus
    if 0 <= char_value <= 9:
        return str(char_value)
    raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")

def is_valid(code):
    if is_blank_or_null(code):
        return False
    try:
        modulus_result = calculate_modulus(code, True)
        return modulus_result == 0
    except CheckDigitException:
        return False

def run(operation, data):
    if operation == "calculate":
        try:
            return calculate(data)
        except CheckDigitException as e:
            raise ValueError(str(e))
    elif operation == "isValid":
        return is_valid(data)
    raise ValueError(f"Unknown operation: {operation}")