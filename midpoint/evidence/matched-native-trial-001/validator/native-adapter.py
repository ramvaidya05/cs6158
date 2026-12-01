import sys
sys.path.insert(0,'/package')
from src.main.org.apache.commons.validator.routines.checkdigit.LuhnCheckDigit import LuhnCheckDigit
from src.main.org.apache.commons.validator.routines.checkdigit.CheckDigitException import CheckDigitException

def run(operation, data):
    try:
        if operation == "calculate":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.calculate(data)
        if operation == "isValid":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.isValid(data)
    except CheckDigitException as exc:
        raise ValueError(str(exc)) from exc
    raise TypeError("unknown operation")
