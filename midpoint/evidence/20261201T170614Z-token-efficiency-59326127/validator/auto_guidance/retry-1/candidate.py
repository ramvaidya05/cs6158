class CheckDigitException(Exception):
    pass

def _is_blank_or_null(s):
    if s is None:
        return True
    return len(s.strip()) == 0

def _to_int(character, left_pos):
    if '0' <= character <= '9':
        return ord(character) - ord('0')
    raise CheckDigitException(f"Invalid Character[{left_pos}] = '{character}'")

def _weighted_value(char_value, right_pos):
    # Java: POSITION_WEIGHT = {2, 1}. rightPos % 2 gives index.
    # rightPos even (0) -> 2, odd (1) -> 1
    weight = 2 if (right_pos % 2 == 0) else 1
    weighted_val = char_value * weight
    return (weighted_val - 9) if (weighted_val > 9) else weighted_val

def _calculate_modulus(code, includes_check_digit):
    total = 0
    length = len(code)
    lth = length + (0 if includes_check_digit else 1)
    for i in range(length):
        left_pos = i + 1
        right_pos = lth - i
        char_value = _to_int(code[i], left_pos)
        total += _weighted_value(char_value, right_pos)
    if total == 0:
        raise CheckDigitException("Invalid code, sum is zero")
    return total % 10

def run(operation, data):
    if operation == "isValid":
        if _is_blank_or_null(data):
            return False
        try:
            return _calculate_modulus(data, True) == 0
        except CheckDigitException:
            return False
    elif operation == "calculate":
        if _is_blank_or_null(data):
            raise CheckDigitException("Code is missing")
        modulus_result = _calculate_modulus(data, False)
        # (modulus - modulusResult) % modulus
        char_value = (10 - modulus_result) % 10
        if 0 <= char_value <= 9:
            return str(char_value)
        raise CheckDigitException(f"Invalid Check Digit Value ={char_value}")
    else:
        raise ValueError(f"Unknown operation: {operation}")