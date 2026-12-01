from __future__ import annotations

def _alphatrans_import_stub(*args, **kwargs):
    raise RuntimeError("dynamic import is disabled by the harness dependency policy")

# ---- AlphaTrans module routines.checkdigit.CheckDigitException ----
import re
import io


class CheckDigitException(Exception):

    __serialVersionUID: int = -3519894732624685477
    @staticmethod
    def CheckDigitException2() -> CheckDigitException:
        return CheckDigitException(None, None)
    @staticmethod
    def CheckDigitException1(msg: str) -> CheckDigitException:
        return CheckDigitException(msg, None)
    def __init__(self, msg: str, cause: BaseException) -> None:
        super().__init__(msg)
        self.__cause__ = cause

# ---- AlphaTrans module routines.checkdigit.CheckDigit ----
import re
from abc import ABC
import io


class CheckDigit(ABC):

    def isValid(self, code: str) -> bool:
        # Implement the logic for validating the code here
        # For now, we'll assume a placeholder implementation
        return True  # Replace with actual validation logic
    def calculate(self, code: str) -> str:
        # Implement the logic for calculating the check digit here
        # Raise CheckDigitException if necessary
        pass

# ---- AlphaTrans module routines.checkdigit.ModulusCheckDigit ----
import re
import numbers
from abc import ABC
import io
import os


class ModulusCheckDigit(CheckDigit, ABC):

    __modulus: int = 0

    __serialVersionUID: int = 2948962251251528941
    def calculate(self, code: str) -> str:
        if code is None or len(code) == 0:
            raise CheckDigitException.CheckDigitException1("Code is missing")
        
        modulus_result = self._calculateModulus(code, False)
        char_value = (self._ModulusCheckDigit__modulus - modulus_result) % self._ModulusCheckDigit__modulus
        return self._toCheckDigit(char_value)
    def isValid(self, code: str) -> bool:
        if code is None or len(code) == 0:
            return False
        try:
            modulus_result = self._calculateModulus(code, True)
            return modulus_result == 0
        except CheckDigitException:
            return False
    @staticmethod
    def sumDigits(number: int) -> int:
        total = 0
        todo = number
        while todo > 0:
            total += todo % 10  # Add the last digit to total
            todo = todo // 10  # Remove the last digit
        return total
    def _toCheckDigit(self, charValue: int) -> str:
        if 0 <= charValue <= 9:  # CHECKSTYLE IGNORE MagicNumber
            return str(charValue)
        raise CheckDigitException.CheckDigitException1(f"Invalid Check Digit Value = {charValue}")
    def _toInt(self, character: str, leftPos: int, rightPos: int) -> int:
        if character.isdigit():
            return int(character)
        raise CheckDigitException.CheckDigitException1(
            f"Invalid Character[{leftPos}] = '{character}'"
        )
    def _calculateModulus(self, code: str, includesCheckDigit: bool) -> int:
        total = 0
        for i in range(len(code)):
            lth = len(code) + (0 if includesCheckDigit else 1)
            leftPos = i + 1
            rightPos = lth - i
            charValue = self._toInt(code[i], leftPos, rightPos)
            total += self._weightedValue(charValue, leftPos, rightPos)
        
        if total == 0:
            raise CheckDigitException.CheckDigitException1("Invalid code, sum is zero")
        
        return total % self._ModulusCheckDigit__modulus
    def getModulus(self) -> int:
        return self.__modulus
    def __init__(self, modulus: int) -> None:
        self.__modulus = modulus
    def _weightedValue(self, charValue: int, leftPos: int, rightPos: int) -> int:
        raise NotImplementedError("Subclasses must implement this method")

# ---- AlphaTrans module routines.checkdigit.LuhnCheckDigit ----
import re
import numbers
import io
import typing
from typing import *
import os


class LuhnCheckDigit(ModulusCheckDigit):

    LUHN_CHECK_DIGIT: CheckDigit = None
    __POSITION_WEIGHT: typing.List[int] = [2, 1]
    __serialVersionUID: int = -2976900113942875999


    @staticmethod
    def initialize_fields() -> None:
        LuhnCheckDigit.LUHN_CHECK_DIGIT: CheckDigit = LuhnCheckDigit()

    def _weightedValue(self, charValue: int, leftPos: int, rightPos: int) -> int:
        weight = self.__POSITION_WEIGHT[rightPos % 2]
        weightedValue = charValue * weight
        return (weightedValue - 9) if weightedValue > 9 else weightedValue
    def __init__(self) -> None:
        super().__init__(10)  # CHECKSTYLE IGNORE MagicNumber


LuhnCheckDigit.initialize_fields()
# ---- harness interface wrapper ----

def run(operation, data):
    try:
        if operation == "calculate":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.calculate(data)
        if operation == "isValid":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.isValid(data)
    except CheckDigitException as exc:
        raise ValueError(str(exc)) from exc
    raise TypeError("unknown operation")
