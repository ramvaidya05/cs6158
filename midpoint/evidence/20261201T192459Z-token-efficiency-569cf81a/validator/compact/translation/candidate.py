class CheckDigitException(Exception): pass

def is_blank_or_null(code):
    return code is None or len(code.strip()) == 0

def to_int(character, left_pos):
    if character.isdigit():
        return int(character)
    raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

def weighted_value(char_value, right_pos):
    position_weight = [2, 1]
    weight = position_weight[right_pos % 2]
    weighted_val = char_value * weight
    return weighted_val - 9 if weighted_val > 9 else weighted_val

def calculate_modulus(code, includes_check_digit, modulus):
    total = 0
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
    modulus = 10
    modulus_result = calculate_modulus(code, False, modulus)
    char_value = (modulus - modulus_result) % modulus
    if 0 <= char_value <= 9:
        return str(char_value)
    raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")

def is_valid(code):
    if is_blank_or_null(code):
        return False
    try:
        modulus_result = calculate_modulus(code, True, 10)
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