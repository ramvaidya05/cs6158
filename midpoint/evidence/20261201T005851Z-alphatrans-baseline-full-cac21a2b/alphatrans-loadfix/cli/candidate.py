from __future__ import annotations

def _alphatrans_import_stub(*args, **kwargs):
    raise RuntimeError("dynamic import is disabled by the harness dependency policy")

# ---- AlphaTrans module OptionValidator ----
import re
import io


class OptionValidator:

    @staticmethod
    def validate(option: str) -> str:
        if option is None:
            return None

        if len(option) == 1:
            ch = option[0]

            if not OptionValidator.__isValidOpt(ch):
                raise ValueError(f"Illegal option name '{ch}'")
        else:
            for ch in option:
                if not OptionValidator.__isValidChar(ch):
                    raise ValueError(
                        f"The option '{option}' contains an illegal character : '{ch}'"
                    )

        return option
    @staticmethod
    def __isValidOpt(c: str) -> bool:
        return OptionValidator.__isValidChar(c) or c in {'?', '@'}
    @staticmethod
    def __isValidChar(c: str) -> bool:
        return c.isidentifier() or c.isdigit() or c == '_'

# ---- AlphaTrans module Option ----
import time
import copy
import re
import io
import typing
from typing import *


class Option():

    UNLIMITED_VALUES: int = -2
    UNINITIALIZED: int = -1
    __valuesep: str = '\u0000'

    __values: typing.List[str] = []

    __type: typing.Type[str] = str
    __argCount: int = UNINITIALIZED
    __optionalArg: bool = False

    __required: bool = False

    __description: str = ''

    __argName: str = ''

    __longOption: str = ''

    __option: str = ''

    __serialVersionUID: int = 1
    def toString(self) -> str:
        buf = "[ option: "
        buf += self.__option

        if self.__longOption:
            buf += f" {self.__longOption}"

        buf += " "

        if self.hasArgs():
            buf += "[ARG...]"
        elif self.hasArg():
            buf += " [ARG]"

        buf += f" :: {self.__description}"

        if self.__type:
            buf += f" :: {self.__type}"

        buf += " ]"

        return buf
    def setType1(self, type_: typing.Any) -> None:
        self.setType0(type_)
    def hashCode(self) -> int:
        return hash((self._Option__longOption, self._Option__option))
    def equals(self, obj: typing.Any) -> bool:
        if self is obj:
            return True
        if not isinstance(obj, AT_Option):
            return False
        return self.__longOption == obj._Option__longOption and self.__option == obj._Option__option
    def clone(self) -> typing.Any:
        try:
            option = AT_Option()
            option.__values = self.__values.copy()
            option.__option = self.__option
            return option
        except Exception as e:
            raise RuntimeError(f"A cloning error occurred: {str(e)}")
    def addValue(self, value: str) -> bool:
        raise NotImplementedError(
            "The addValue method is not intended for client use. "
            "Subclasses should use the addValueForProcessing method instead."
        )
    def setValueSeparator(self, sep: str) -> None:
        self.__valuesep = sep
    def setType0(self, type_: typing.Type[typing.Any]) -> None:
        self.__type = type_
    def setRequired(self, required: bool) -> None:
        self.__required = required
    def setOptionalArg(self, optionalArg: bool) -> None:
        self.__optionalArg = optionalArg
    def setLongOpt(self, longOpt: str) -> None:
        self.__longOption = longOpt
    def setDescription(self, description: str) -> None:
        self.__description = description
    def setArgs(self, num: int) -> None:
        self.__argCount = num
    def setArgName(self, argName: str) -> None:
        self.__argName = argName
    def isRequired(self) -> bool:
        return self.__required
    def hasValueSeparator(self) -> bool:
        return ord(self.__valuesep) > 0
    def hasOptionalArg(self) -> bool:
        return self.__optionalArg
    def hasLongOpt(self) -> bool:
        return self.__longOption is not None
    def hasArgs(self) -> bool:
        return self.__argCount > 1 or self.__argCount == self.UNLIMITED_VALUES
    def hasArgName(self) -> bool:
        return self.__argName is not None and len(self.__argName) > 0
    def hasArg(self) -> bool:
        return self.__argCount > 0 or self.__argCount == self.UNLIMITED_VALUES
    def getValuesList(self) -> typing.List[str]:
        return self.__values
    def getValueSeparator(self) -> str:
        return self.__valuesep
    def getValues(self) -> typing.Optional[typing.List[str]]:
        return None if self.__hasNoValues() else self.__values
    def getValue2(self, defaultValue: str) -> str:
        value = self.getValue0()
        return value if value is not None else defaultValue
    def getValue1(self, index: int) -> str:
        return None if self.__hasNoValues() else self.__values[index]
    def getValue0(self) -> str:
        return None if self.__hasNoValues() else self.__values[0]
    def getType(self) -> typing.Any:
        return self.__type
    def getOpt(self) -> str:
        return self.__option
    def getLongOpt(self) -> str:
        return self.__longOption
    def getId(self) -> int:
        return ord(self.getKey()[0])
    def getDescription(self) -> str:
        return self.__description
    def getArgs(self) -> int:
        return self.__argCount
    def getArgName(self) -> str:
        return self.__argName
    @staticmethod
    def Option2(option: str, hasArg: bool, description: str) -> AT_Option:
        return AT_Option(0, option, None, description, hasArg, None)
    def __init__(self, constructorId: int, option: str, longOption: str, description: str, hasArg: bool, builder: Builder__Option) -> None:
        if constructorId == -1:
            self.__argName = None
            self.__description = ""
            self.__longOption = None
            self.__argCount = 1
            self.__option = None
            self.__optionalArg = False
            self.__required = False
            self.__type = None
            self.__valuesep = '\u0000'
        elif constructorId == 0:
            self.__option = OptionValidator.validate(option)
            self.__longOption = longOption

            if hasArg:
                self.__argCount = 1

            self.__description = description
        else:
            self.__argName = builder._Builder__argName
            self.__description = builder._Builder__description
            self.__longOption = builder._Builder__longOption
            self.__argCount = builder._Builder__argCount
            self.__option = builder._Builder__option
            self.__optionalArg = builder._Builder__optionalArg
            self.__required = builder._Builder__required
            self.__type = builder._Builder__type
            self.__valuesep = builder._Builder__valueSeparator
    @staticmethod
    def builder1(option: str) -> Builder__Option:
        return Builder__Option(option)
    @staticmethod
    def builder0() -> Builder__Option:
        return AT_Option.builder1(None)
    def __processValue(self, value: str) -> None:
        if self.hasValueSeparator():
            sep = self.getValueSeparator()
            index = value.find(sep)

            while index != -1:
                if len(self.__values) == self.__argCount - 1:
                    break

                self.__add(value[:index])
                value = value[index + 1:]
                index = value.find(sep)

        self.__add(value)
    def __hasNoValues(self) -> bool:
        return len(self.__values) == 0
    def __add(self, value: str) -> None:
        if not self.acceptsArg():
            raise RuntimeError("Cannot add value, list full.")
        
        self.__values.append(value)
    def requiresArg(self) -> bool:
        if self.__optionalArg:
            return False
        if self.__argCount == AT_Option.UNLIMITED_VALUES:
            return len(self.__values) == 0
        return self.acceptsArg()
    def getKey(self) -> str:
        return self.__option if self.__option is not None else self.__longOption
    def clearValues(self) -> None:
        self.__values.clear()
    def addValueForProcessing(self, value: str) -> None:
        if self.__argCount == self.UNINITIALIZED:
            raise RuntimeError("NO_ARGS_ALLOWED")
        self.__processValue(value)
    def acceptsArg(self) -> bool:
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and \
               (self.__argCount <= 0 or len(self.__values) < self.__argCount)
AT_Option = Option
class Builder:

    __valueSeparator: str = '\u0000'

    __type: typing.Type[str] = str
    __argCount: int = None
    __optionalArg: bool = False

    __required: bool = False

    __argName: str = ''

    __longOption: str = ''

    __description: str = ''

    __option: str = ''



    @staticmethod
    def initialize_fields() -> None:
        Builder__Option.__argCount: int = AT_Option.UNINITIALIZED

    def valueSeparator1(self, sep: str) -> Builder__Option:
        self.__valueSeparator = sep
        return self
    def valueSeparator0(self) -> Builder__Option:
        return self.valueSeparator1('=')
    def type_(self, type_: typing.Type[typing.Any]) -> Builder__Option:
        self.__type = type_
        return self
    def required1(self, required: bool) -> Builder__Option:
        self.__required = required
        return self
    def required0(self) -> Builder__Option:
        return self.required1(True)
    def optionalArg(self, isOptional: bool) -> Builder__Option:
        self.__optionalArg = isOptional
        return self
    def option(self, option: str) -> Builder__Option:
        self.__option = OptionValidator.validate(option)
        return self
    def numberOfArgs(self, numberOfArgs: int) -> Builder__Option:
        self.__argCount = numberOfArgs
        return self
    def longOpt(self, longOpt: str) -> Builder__Option:
        self.__longOption = longOpt
        return self
    def hasArgs(self) -> Builder__Option:
        self.__argCount = AT_Option.UNLIMITED_VALUES
        return self
    def hasArg1(self, hasArg: bool) -> Builder__Option:
        self.__argCount = 1 if hasArg else AT_Option.UNINITIALIZED
        return self
    def hasArg0(self) -> Builder__Option:
        return self.hasArg1(True)
    def desc(self, description: str) -> Builder__Option:
        self.__description = description
        return self
    def build(self) -> AT_Option:
        if not self.__option and not self.__longOption:
            raise ValueError("Either opt or longOpt must be specified")
        return AT_Option(3, None, None, None, False, self)
    def argName(self, argName: str) -> Builder__Option:
        self.__argName = argName
        return self
    def __init__(self, option: str) -> None:
        self.option(option)
Builder__Option = Builder


Builder__Option.initialize_fields()
# ---- AlphaTrans module ParseException ----
import re
import io


class ParseException(Exception):

    __serialVersionUID: int = 9112808380089253192
    def __init__(self, message: str) -> None:
        super().__init__(message)

# ---- AlphaTrans module AlreadySelectedException ----
import re
import io


class AlreadySelectedException(ParseException):

    __option: AT_Option = None

    __group: AT_OptionGroup = None

    __serialVersionUID: int = 3674381532418544760
    def getOptionGroup(self) -> AT_OptionGroup:
        return self.__group
    def getOption(self) -> AT_Option:
        return self.__option
    @staticmethod
    def AlreadySelectedException1(group: AT_OptionGroup, option: AT_Option) -> AlreadySelectedException:
        message = (
            f"The option '{option.getKey()}' was specified but an option from this group "
            f"has already been selected: '{group.getSelected()}'"
        )
        return AlreadySelectedException(message, group, option)
    @staticmethod
    def AlreadySelectedException0(message: str) -> AlreadySelectedException:
        return AlreadySelectedException(message, None, None)
    def __init__(self, message: str, group: AT_OptionGroup, option: AT_Option) -> None:
        super().__init__(message)
        self.__group = group
        self.__option = option

# ---- AlphaTrans module OptionGroup ----
import re
import enum
import io
import typing
from typing import *


class OptionGroup():

    __required: bool = False

    __selected: str = ''

    __optionMap: typing.Dict[str, AT_Option] = {}

    __serialVersionUID: int = 1
    def toString(self) -> str:
        buff = []

        options = list(self.getOptions())
        buff.append("[")

        for i, option in enumerate(options):
            if option.getOpt() is not None:
                buff.append("-")
                buff.append(option.getOpt())
            else:
                buff.append("--")
                buff.append(option.getLongOpt())

            if option.getDescription() is not None:
                buff.append(" ")
                buff.append(option.getDescription())

            if i < len(options) - 1:
                buff.append(", ")

        buff.append("]")

        return "".join(buff)
    def setSelected(self, option: AT_Option) -> None:
        if option is None:
            self.__selected = None
            return

        if self.__selected is not None and self.__selected != option.getKey():
            raise AlreadySelectedException.AlreadySelectedException1(self, option)
        
        self.__selected = option.getKey()
    def setRequired(self, required: bool) -> None:
        self.__required = required
    def isRequired(self) -> bool:
        return self.__required
    def getSelected(self) -> str:
        return self.__selected
    def getOptions(self) -> typing.Collection[AT_Option]:
        return self.__optionMap.values()
    def getNames(self) -> typing.Collection[str]:
        return self.__optionMap.keys()
    def addOption(self, option: AT_Option) -> AT_OptionGroup:
        self.__optionMap[option.getKey()] = option
        return self
AT_OptionGroup = OptionGroup

# ---- AlphaTrans module Util ----
import re
import io
import typing
from typing import *


class Util:

    EMPTY_STRING_ARRAY: typing.List[str] = []
    @staticmethod
    def stripLeadingHyphens(str_: str) -> str:
        if str_ is None:
            return None
        if str_.startswith("--"):
            return str_[2:]
        if str_.startswith("-"):
            return str_[1:]
        return str_
    @staticmethod
    def stripLeadingAndTrailingQuotes(str_: str) -> str:
        length = len(str_)
        if (length > 1
                and str_.startswith('"')
                and str_.endswith('"')
                and '"' not in str_[1:length - 1]):
            str_ = str_[1:length - 1]
        return str_

# ---- AlphaTrans module Options ----
import re
import io
import typing
from typing import *


class Options():

    __optionGroups: typing.Dict[str, AT_OptionGroup] = {}

    __requiredOpts: typing.List[typing.Any] = []

    __longOpts: typing.Dict[str, AT_Option] = {}

    __shortOpts: typing.Dict[str, AT_Option] = {}

    __serialVersionUID: int = 1
    def toString(self) -> str:
        buf = []
        buf.append("[ Options: [ short ")
        buf.append(str(self.__shortOpts))
        buf.append(" ] [ long ")
        buf.append(str(self.__longOpts))
        buf.append(" ]")
        return ''.join(buf)
    def hasShortOption(self, opt: str) -> bool:
        opt = Util.stripLeadingHyphens(opt)
        return opt in self.__shortOpts
    def hasOption(self, opt: str) -> bool:
        opt = Util.stripLeadingHyphens(opt)
        return opt in self.__shortOpts or opt in self.__longOpts
    def hasLongOption(self, opt: str) -> bool:
        opt = Util.stripLeadingHyphens(opt)
        return opt in self.__longOpts
    def getRequiredOptions(self) -> typing.List[typing.Any]:
        return list(self.__requiredOpts)
    def getOptions(self) -> typing.Collection[AT_Option]:
        return typing.cast(typing.Collection[AT_Option], self.helpOptions())
    def getOptionGroup(self, opt: AT_Option) -> AT_OptionGroup:
        return self.__optionGroups.get(opt.getKey())
    def getOption(self, opt: str) -> AT_Option:
        opt = Util.stripLeadingHyphens(opt)

        if opt in self.__shortOpts:
            return self.__shortOpts[opt]

        return self.__longOpts.get(opt)
    def getMatchingOptions(self, opt: str) -> typing.List[str]:
        opt = Util.stripLeadingHyphens(opt)

        matchingOpts: typing.List[str] = []

        if opt in self.__longOpts:
            return [opt]

        for longOpt in self.__longOpts.keys():
            if longOpt.startswith(opt):
                matchingOpts.append(longOpt)

        return matchingOpts
    def addRequiredOption(self, opt: str, longOpt: str, hasArg: bool, description: str) -> AT_Options:
        option = AT_Option(0, opt, longOpt, description, hasArg, None)
        option.setRequired(True)
        self.addOption0(option)
        return self
    def addOptionGroup(self, group: AT_OptionGroup) -> AT_Options:
        if group.isRequired():
            self.__requiredOpts.append(group)

        for option in group.getOptions():
            option.setRequired(False)
            self.addOption0(option)

            self.__optionGroups[option.getKey()] = group

        return self
    def addOption3(self, opt: str, longOpt: str, hasArg: bool, description: str) -> AT_Options:
        self.addOption0(AT_Option(0, opt, longOpt, description, hasArg, None))
        return self
    def addOption2(self, opt: str, description: str) -> AT_Options:
        self.addOption3(opt, None, False, description)
        return self
    def addOption1(self, opt: str, hasArg: bool, description: str) -> AT_Options:
        self.addOption3(opt, None, hasArg, description)
        return self
    def addOption0(self, opt: AT_Option) -> AT_Options:
        key = opt.getKey()

        if opt.hasLongOpt():
            self.__longOpts[opt.getLongOpt()] = opt

        if opt.isRequired():
            if key in self.__requiredOpts:
                self.__requiredOpts.remove(key)
            self.__requiredOpts.append(key)

        self.__shortOpts[key] = opt

        return self
    def helpOptions(self) -> typing.List[AT_Option]:
        return list(self.__shortOpts.values())
    def getOptionGroups(self) -> typing.Collection[AT_OptionGroup]:
        return set(self.__optionGroups.values())
AT_Options = Options

# ---- AlphaTrans module UnrecognizedOptionException ----
import re
import io


class UnrecognizedOptionException(ParseException):

    __option: str = ''

    __serialVersionUID: int = -252504690284625623
    def getOption(self) -> str:
        return self.__option
    @staticmethod
    def UnrecognizedOptionException1(message: str) -> UnrecognizedOptionException:
        return UnrecognizedOptionException(message, None)
    def __init__(self, message: str, option: str) -> None:
        super().__init__(message)
        self.__option = option

# ---- AlphaTrans module AmbiguousOptionException ----
import re
from io import StringIO
import io
import typing


class AmbiguousOptionException(UnrecognizedOptionException):

    __matchingOptions: typing.Collection[str] = None

    __serialVersionUID: int = 5829816121277947229
    def getMatchingOptions(self) -> typing.Collection[str]:
        return self.__matchingOptions
    def __init__(self, option: str, matchingOptions: typing.Collection[str]) -> None:
        super().__init__(self.__createMessage(option, matchingOptions), option)
        self.__matchingOptions = matchingOptions
    @staticmethod
    def __createMessage(option: str, matchingOptions: typing.Collection[str]) -> str:
        buf = io.StringIO()
        buf.write(f"Ambiguous option: '{option}'  (could be: ")

        it = iter(matchingOptions)
        for match in it:
            buf.write(f"'{match}'")
            if match != list(matchingOptions)[-1]:  # Check if it's not the last element
                buf.write(", ")

        buf.write(")")
        return buf.getvalue()

# ---- AlphaTrans module PatternOptionBuilder ----
import time
import re
import pathlib
import io
import numbers
import typing
from typing import *
import datetime
import urllib


class PatternOptionBuilder:

    URL_VALUE: typing.Type[urllib.parse.ParseResult] = urllib.parse.ParseResult
    FILES_VALUE: typing.Type[typing.List[pathlib.Path]] = list[pathlib.Path]
    FILE_VALUE: typing.Type[pathlib.Path] = pathlib.Path
    EXISTING_FILE_VALUE: typing.Type[io.FileIO] = io.FileIO
    CLASS_VALUE: typing.Type[typing.Any] = type
    DATE_VALUE: typing.Type[typing.Union[datetime.date, datetime.datetime]] = datetime.date
    NUMBER_VALUE: typing.Type[typing.Union[int, float, numbers.Number]] = numbers.Number
    OBJECT_VALUE: typing.Type[typing.Any] = object
    STRING_VALUE: typing.Type[str] = str
    @staticmethod
    def parsePattern(pattern: str) -> AT_Options:
        opt = ' '
        required = False
        type_ = None

        options = AT_Options()

        for i in range(len(pattern)):
            ch = pattern[i]

            if not PatternOptionBuilder.isValueCode(ch):
                if opt != ' ':
                    option = Builder__Option.builder1(str(opt)) \
                                    .hasArg1(type_ is not None) \
                                    .required1(required) \
                                    .type_(type_) \
                                    .build()

                    options.addOption0(option)
                    required = False
                    type_ = None
                    opt = ' '

                opt = ch
            elif ch == '!':
                required = True
            else:
                type_ = PatternOptionBuilder.getValueClass(ch)

        if opt != ' ':
            option = Builder__Option.builder1(str(opt)) \
                            .hasArg1(type_ is not None) \
                            .required1(required) \
                            .type_(type_) \
                            .build()

            options.addOption0(option)

        return options
    @staticmethod
    def isValueCode(ch: str) -> bool:
        return ch in {'@', ':', '%', '+', '#', '<', '>', '*', '/', '!'}
    @staticmethod
    def getValueClass(ch: str) -> typing.Any:
        match ch:
            case '@':
                return PatternOptionBuilder.OBJECT_VALUE
            case ':':
                return PatternOptionBuilder.STRING_VALUE
            case '%':
                return PatternOptionBuilder.NUMBER_VALUE
            case '+':
                return PatternOptionBuilder.CLASS_VALUE
            case '#':
                return PatternOptionBuilder.DATE_VALUE
            case '<':
                return PatternOptionBuilder.EXISTING_FILE_VALUE
            case '>':
                return PatternOptionBuilder.FILE_VALUE
            case '*':
                return PatternOptionBuilder.FILES_VALUE
            case '/':
                return PatternOptionBuilder.URL_VALUE
        return None

# ---- AlphaTrans module TypeHandler ----
import time
import re
import pathlib
import io
import numbers
import typing
from typing import *
import datetime
import urllib


class TypeHandler:

    @staticmethod
    def createValue0(str_: str, clazz: typing.Type[typing.Any]) -> typing.Any:
        if clazz == PatternOptionBuilder.STRING_VALUE:
            return str_
        if clazz == PatternOptionBuilder.OBJECT_VALUE:
            return TypeHandler.createObject(str_)
        if clazz == PatternOptionBuilder.NUMBER_VALUE:
            return TypeHandler.createNumber(str_)
        if clazz == PatternOptionBuilder.DATE_VALUE:
            return TypeHandler.createDate(str_)
        if clazz == PatternOptionBuilder.CLASS_VALUE:
            return TypeHandler.createClass(str_)
        if clazz == PatternOptionBuilder.FILE_VALUE:
            return TypeHandler.createFile(str_)
        if clazz == PatternOptionBuilder.EXISTING_FILE_VALUE:
            return TypeHandler.openFile(str_)
        if clazz == PatternOptionBuilder.FILES_VALUE:
            return TypeHandler.createFiles(str_)
        if clazz == PatternOptionBuilder.URL_VALUE:
            return TypeHandler.createURL(str_)
        raise ParseException(f"Unable to handle the class: {clazz}")
    @staticmethod
    def openFile(str_: str) -> typing.Union[io.FileIO, io.BufferedReader]:
        try:
            return open(str_, 'rb')
        except FileNotFoundError as e:
            raise ParseException(f"Unable to find file: {str_}")
    @staticmethod
    def createValue1(str_: str, obj: typing.Any) -> typing.Any:
        return TypeHandler.createValue0(str_, typing.cast(typing.Type[typing.Any], obj))
    @staticmethod
    def createURL(str_: str) -> urllib.parse.ParseResult:
        try:
            return urllib.parse.urlparse(str_)
        except ValueError:
            raise ParseException(f"Unable to parse the URL: {str_}")
    @staticmethod
    def createObject(classname: str) -> typing.Any:
        try:
            # Dynamically import the module and class
            components = classname.split('.')
            module_name = '.'.join(components[:-1])
            class_name = components[-1]
            module = _alphatrans_import_stub(module_name, fromlist=[class_name])
            cls = getattr(module, class_name)
        except (ImportError, AttributeError):
            raise ParseException(f"Unable to find the class: {classname}")

        try:
            # Create an instance of the class
            return cls()
        except Exception as e:
            raise ParseException(f"{type(e).__name__}; Unable to create an instance of: {classname}")
    @staticmethod
    def createNumber(str_: str) -> typing.Union[int, float, numbers.Number]:
        try:
            if '.' in str_:
                return float(str_)
            return int(str_)
        except ValueError as e:
            raise ParseException(e.args[0])
    @staticmethod
    def createFiles(str_: str) -> typing.List[pathlib.Path]:
        raise NotImplementedError("Not yet implemented")
    @staticmethod
    def createFile(str_: str) -> pathlib.Path:
        return pathlib.Path(str_)
    @staticmethod
    def createDate(str_: str) -> typing.Union[datetime.datetime, datetime.date]:
        raise NotImplementedError("Not yet implemented")
    @staticmethod
    def createClass(classname: str) -> typing.Type[typing.Any]:
        try:
            return _alphatrans_import_stub(classname)
        except ModuleNotFoundError as e:
            raise ParseException(f"Unable to find the class: {classname}") from e

# ---- AlphaTrans module CommandLine ----
import re
import io
import typing
from typing import *
import configparser


class CommandLine():

    __options: typing.List[AT_Option] = []

    __args: typing.List[str] = []

    __serialVersionUID: int = 1
    def getOptionObject1(self, opt: str) -> typing.Any:
        try:
            return self.getParsedOptionValue2(opt)
        except ParseException as pe:
            print(f"Exception found converting {opt} to desired type: {pe}")
            return None
    def getOptionObject0(self, opt: str) -> typing.Any:
        return self.getOptionObject1(str(opt))
    def iterator(self) -> typing.Iterator[AT_Option]:
        return iter(self.__options)
    def hasOption2(self, opt: str) -> bool:
        return self.hasOption1(self.__resolveOption(opt))
    def hasOption1(self, opt: AT_Option) -> bool:
        return opt in self.__options
    def hasOption0(self, opt: str) -> bool:
        return self.hasOption2(str(opt))
    def getParsedOptionValue2(self, opt: str) -> typing.Any:
        return self.getParsedOptionValue1(self.__resolveOption(opt))
    def getParsedOptionValue1(self, option: AT_Option) -> typing.Any:
        if option is None:
            return None
        res = self.getOptionValue2(option)
        if res is None:
            return None
        return TypeHandler.createValue1(res, option.getType())
    def getParsedOptionValue0(self, opt: str) -> typing.Any:
        return self.getParsedOptionValue2(str(opt))
    def getOptionValues2(self, opt: str) -> Union[List[str], None]:
        return self.getOptionValues1(self.__resolveOption(opt))
    def getOptionValues1(self, option: AT_Option) -> Union[List[str], None]:
        values: List[str] = []

        for processed_option in self.__options:
            if processed_option.equals(option):
                values.extend(processed_option.getValuesList())

        return None if not values else values
    def getOptionValues0(self, opt: str) -> Union[List[str], None]:
        return self.getOptionValues2(str(opt))
    def getOptionValue5(self, opt: str, defaultValue: str) -> str:
        return self.getOptionValue3(self.__resolveOption(opt), defaultValue)
    def getOptionValue4(self, opt: str) -> str:
        return self.getOptionValue2(self.__resolveOption(opt))
    def getOptionValue3(self, option: AT_Option, defaultValue: str) -> str:
        answer = self.getOptionValue2(option)
        return answer if answer is not None else defaultValue
    def getOptionValue2(self, option: AT_Option) -> Union[str, None]:
        if option is None:
            return None
        values = self.getOptionValues1(option)
        return None if values is None else values[0]
    def getOptionValue1(self, opt: str, defaultValue: str) -> str:
        return self.getOptionValue5(str(opt), defaultValue)
    def getOptionValue0(self, opt: str) -> str:
        return self.getOptionValue4(str(opt))
    def getOptions(self) -> typing.List[AT_Option]:
        processed = self.__options
        return list(processed)
    def getOptionProperties1(self, opt: str) -> typing.Union[configparser.ConfigParser, typing.Dict]:
        props = {}

        for option in self.__options:
            if opt == option.getOpt() or opt == option.getLongOpt():
                values = option.getValuesList()
                if len(values) >= 2:
                    props[values[0]] = values[1]
                elif len(values) == 1:
                    props[values[0]] = "true"

        return props
    def getOptionProperties0(self, option: AT_Option) -> typing.Union[configparser.ConfigParser, typing.Dict]:
        props = {}

        for processed_option in self.__options:
            if processed_option.equals(option):
                values = processed_option.getValuesList()
                if len(values) >= 2:
                    props[values[0]] = values[1]
                elif len(values) == 1:
                    props[values[0]] = "true"

        return props
    def getArgs(self) -> typing.List[str]:
        return list(self.__args)
    def getArgList(self) -> typing.List[str]:
        return self.__args
    def _addOption(self, opt: AT_Option) -> None:
        self.__options.append(opt)
    def _addArg(self, arg: str) -> None:
        self.__args.append(arg)
    def __init__(self) -> None:
        raise NotImplementedError("CommandLine is protected and cannot be instantiated directly.")
    def __resolveOption(self, opt: str) -> AT_Option:
        opt = Util.stripLeadingHyphens(opt)
        for option in self.__options:
            if opt == option.getOpt() or opt == option.getLongOpt():
                return option
        return None
AT_CommandLine = CommandLine
class Builder:

    __commandLine: AT_CommandLine = None


    @staticmethod
    def initialize_fields() -> None:
        Builder__CommandLine.__commandLine: AT_CommandLine = AT_CommandLine()

    def build(self) -> AT_CommandLine:
        return self.__commandLine
    def addOption(self, opt: AT_Option) -> Builder__CommandLine:
        self.__commandLine._addOption(opt)
        return self
    def addArg(self, arg: str) -> Builder__CommandLine:
        self.__commandLine._addArg(arg)
        return self
Builder__CommandLine = Builder


Builder__CommandLine.initialize_fields()
# ---- AlphaTrans module CommandLineParser ----
import re
from abc import ABC
import io
import typing
from typing import *


class CommandLineParser(ABC):

    def parse1(self, options: AT_Options, arguments: typing.List[str], stopAtNonOption: bool) -> AT_CommandLine:
        # Implementation logic goes here
        # For now, we will leave it as a placeholder
        pass
    def parse0(self, options: AT_Options, arguments: typing.List[str]) -> AT_CommandLine:
        raise ParseException("Method not implemented")

# ---- AlphaTrans module MissingArgumentException ----
import re
import io


class MissingArgumentException(ParseException):

    __option: AT_Option = None

    __serialVersionUID: int = -7098538588704965017
    def getOption(self) -> AT_Option:
        return self.__option
    @staticmethod
    def MissingArgumentException1(constructorId: int, message: str, option: AT_Option) -> MissingArgumentException:
        if constructorId == 1:
            return MissingArgumentException(
                constructorId, f"Missing argument for option: {option.getKey()}", option
            )
        return MissingArgumentException(constructorId, message, option)
    def __init__(self, constructorId: int, message: str, option: AT_Option) -> None:
        super().__init__(message)
        if constructorId == 1:
            self.__option = option

# ---- AlphaTrans module MissingOptionException ----
import re
import enum
from io import StringIO
import io
import typing
from typing import *


class MissingOptionException(ParseException):

    __missingOptions: typing.List[typing.Any] = None

    __serialVersionUID: int = 8161889051578563249
    def getMissingOptions(self) -> typing.List[typing.Any]:
        return self.__missingOptions
    @staticmethod
    def MissingOptionException1(constructorId: int, missingOptions: typing.List[typing.Any], message: str) -> MissingOptionException:
        if constructorId == 1:
            return MissingOptionException(
                constructorId, missingOptions, MissingOptionException.__createMessage(missingOptions)
            )
        return MissingOptionException(constructorId, missingOptions, message)
    def __init__(self, constructorId: int, missingOptions: typing.List[typing.Any], message: str) -> None:
        super().__init__(message)
        if constructorId == 1:
            self.__missingOptions = missingOptions
    @staticmethod
    def __createMessage(missingOptions: typing.List[typing.Any]) -> str:
        buf = io.StringIO()
        buf.write("Missing required option")
        buf.write("" if len(missingOptions) == 1 else "s")
        buf.write(": ")

        it = iter(missingOptions)
        for i, option in enumerate(missingOptions):
            buf.write(str(option))
            if i < len(missingOptions) - 1:
                buf.write(", ")

        return buf.getvalue()

# ---- AlphaTrans module DefaultParser ----
import re
import os
import io
import numbers
import typing
from typing import *
import configparser


class DefaultParser(CommandLineParser):

    _expectedOpts: typing.List[typing.Any] = None

    _skipParsing: bool = False

    _currentOption: AT_Option = None

    _currentToken: str = ''

    _stopAtNonOption: bool = False

    _options: AT_Options = None

    _cmd: AT_CommandLine = None

    __stripLeadingAndTrailingQuotes: bool = False

    __allowPartialMatching: bool = False

    def parse3(self, options: AT_Options, arguments: typing.List[str], properties: typing.Union[configparser.ConfigParser, typing.Dict], stopAtNonOption: bool) -> AT_CommandLine:
        self._options = options
        self._stopAtNonOption = stopAtNonOption
        self._skipParsing = False
        self._currentOption = None
        self._expectedOpts = list(options.getRequiredOptions())

        for group in options.getOptionGroups():
            group.setSelected(None)

        self._cmd = AT_CommandLine()

        if arguments is not None:
            for argument in arguments:
                self.__handleToken(argument)

        self.__checkRequiredArgs()

        self.__handleProperties(properties)

        self._checkRequiredOptions()

        return self._cmd
    def parse2(self, options: AT_Options, arguments: typing.List[str], properties: typing.Union[configparser.ConfigParser, typing.Dict]) -> AT_CommandLine:
        return self.parse3(options, arguments, properties, False)
    def parse1(self, options: AT_Options, arguments: typing.List[str], stopAtNonOption: bool) -> AT_CommandLine:
        return self.parse3(options, arguments, None, stopAtNonOption)
    def parse0(self, options: AT_Options, arguments: typing.List[str]) -> AT_CommandLine:
        return self.parse2(options, arguments, None)
    def _handleConcatenatedOptions(self, token: str) -> None:
        for i in range(1, len(token)):
            ch = str(token[i])

            if not self._options.hasOption(ch):
                self.__handleUnknownToken(token[i:] if self._stopAtNonOption and i > 1 else token)
                break

            self.__handleOption(self._options.getOption(ch))

            if self._currentOption is not None and len(token) != i + 1:
                self._currentOption.addValueForProcessing(
                    self.__stripLeadingAndTrailingQuotesDefaultOff(token[i + 1:])
                )
                break
    def _checkRequiredOptions(self) -> None:
        if self._expectedOpts and len(self._expectedOpts) > 0:
            raise MissingOptionException.MissingOptionException1(1, self._expectedOpts, None)
    def __init__(self, constructorId: int, allowPartialMatching: bool, stripLeadingAndTrailingQuotes: bool) -> None:
        if constructorId == 0:
            self.__allowPartialMatching = allowPartialMatching
            self.__stripLeadingAndTrailingQuotes = None
        elif constructorId == 1:
            self.__allowPartialMatching = allowPartialMatching
            self.__stripLeadingAndTrailingQuotes = stripLeadingAndTrailingQuotes
        else:
            self.__allowPartialMatching = True
            self.__stripLeadingAndTrailingQuotes = None
    @staticmethod
    def builder() -> Builder__DefaultParser:
        return Builder__DefaultParser()
    def __updateRequiredOptions(self, option: AT_Option) -> None:
        if option.isRequired():
            self._expectedOpts.remove(option.getKey())

        option_group = self._options.getOptionGroup(option)
        if option_group is not None:
            if option_group.isRequired():
                self._expectedOpts.remove(option_group)

            option_group.setSelected(option)
    def __stripLeadingAndTrailingQuotesDefaultOn(self, token: str) -> str:
        if self.__stripLeadingAndTrailingQuotes is None or self.__stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token
    def __stripLeadingAndTrailingQuotesDefaultOff(self, token: str) -> str:
        if self.__stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token
    def __isShortOption(self, token: str) -> bool:
        if token is None or not token.startswith("-") or len(token) == 1:
            return False

        pos = token.find("=")
        optName = token[1:] if pos == -1 else token[1:pos]
        if self._options.hasShortOption(optName):
            return True
        return bool(optName) and self._options.hasShortOption(optName[0])
    def __isOption(self, token: str) -> bool:
        return self.__isLongOption(token) or self.__isShortOption(token)
    def __isNegativeNumber(self, token: str) -> bool:
        try:
            float(token)
            return True
        except ValueError:
            return False
    def __isLongOption(self, token: str) -> bool:
        if token is None or not token.startswith("-") or len(token) == 1:
            return False

        pos = token.find("=")
        t = token if pos == -1 else token[:pos]

        if self.__getMatchingLongOptions(t):
            return True
        if self.__getLongPrefix(token) is not None and not token.startswith("--"):
            return True

        return False
    def __isJavaProperty(self, token: str) -> bool:
        opt = token[:1]  # Equivalent to token.substring(0, 1) in Java
        option = self._options.getOption(opt)

        return option is not None and (option.getArgs() >= 2 or option.getArgs() == AT_Option.UNLIMITED_VALUES)
    def __isArgument(self, token: str) -> bool:
        return not self.__isOption(token) or self.__isNegativeNumber(token)
    def __handleUnknownToken(self, token: str) -> None:
        if token.startswith("-") and len(token) > 1 and not self._stopAtNonOption:
            raise UnrecognizedOptionException(f"Unrecognized option: {token}", token)

        self._cmd._addArg(token)
        if self._stopAtNonOption:
            self._skipParsing = True
    def __handleToken(self, token: str) -> None:
        self._currentToken = token

        if self._skipParsing:
            self._cmd._addArg(token)
        elif token == "--":
            self._skipParsing = True
        elif self._currentOption is not None and self._currentOption.acceptsArg() and self.__isArgument(token):
            self._currentOption.addValueForProcessing(self.__stripLeadingAndTrailingQuotesDefaultOn(token))
        elif token.startswith("--"):
            self.__handleLongOption(token)
        elif token.startswith("-") and token != "-":
            self.__handleShortAndLongOption(token)
        else:
            self.__handleUnknownToken(token)

        if self._currentOption is not None and not self._currentOption.acceptsArg():
            self._currentOption = None
    def __handleShortAndLongOption(self, token: str) -> None:
        t = Util.stripLeadingHyphens(token)
        pos = t.find('=')

        if len(t) == 1:
            if self._options.hasShortOption(t):
                self.__handleOption(self._options.getOption(t))
            else:
                self.__handleUnknownToken(token)
        elif pos == -1:
            if self._options.hasShortOption(t):
                self.__handleOption(self._options.getOption(t))
            elif self.__getMatchingLongOptions(t):
                self.__handleLongOptionWithoutEqual(token)
            else:
                opt = self.__getLongPrefix(t)

                if opt and self._options.getOption(opt).acceptsArg():
                    self.__handleOption(self._options.getOption(opt))
                    self._currentOption.addValueForProcessing(
                        self.__stripLeadingAndTrailingQuotesDefaultOff(t[len(opt):])
                    )
                    self._currentOption = None
                elif self.__isJavaProperty(t):
                    self.__handleOption(self._options.getOption(t[:1]))
                    self._currentOption.addValueForProcessing(
                        self.__stripLeadingAndTrailingQuotesDefaultOff(t[1:])
                    )
                    self._currentOption = None
                else:
                    self._handleConcatenatedOptions(token)
        else:
            opt = t[:pos]
            value = t[pos + 1:]

            if len(opt) == 1:
                option = self._options.getOption(opt)
                if option and option.acceptsArg():
                    self.__handleOption(option)
                    self._currentOption.addValueForProcessing(value)
                    self._currentOption = None
                else:
                    self.__handleUnknownToken(token)
            elif self.__isJavaProperty(opt):
                self.__handleOption(self._options.getOption(opt[:1]))
                self._currentOption.addValueForProcessing(opt[1:])
                self._currentOption.addValueForProcessing(value)
                self._currentOption = None
            else:
                self.__handleLongOptionWithEqual(token)
    def __handleProperties(self, properties: typing.Union[configparser.ConfigParser, typing.Dict]) -> None:
        if properties is None:
            return

        for option in properties.keys():
            opt = self._options.getOption(option)
            if opt is None:
                raise UnrecognizedOptionException("Default option wasn't defined", option)

            group = self._options.getOptionGroup(opt)
            selected = group is not None and group.getSelected() is not None

            if not self._cmd.hasOption2(option) and not selected:
                value = properties[option]

                if opt.hasArg():
                    if opt.getValues() is None or len(opt.getValues()) == 0:
                        opt.addValueForProcessing(self.__stripLeadingAndTrailingQuotesDefaultOff(value))
                elif not (value.lower() in ["yes", "true", "1"]):
                    continue

                self.__handleOption(opt)
                self._currentOption = None
    def __handleOption(self, option: AT_Option) -> None:
        self.__checkRequiredArgs()

        # Clone the option
        option = option.clone()

        # Update required options
        self.__updateRequiredOptions(option)

        # Add the option to the command line
        self._cmd._addOption(option)

        # Set the current option based on whether it has arguments
        if option.hasArg():
            self._currentOption = option
        else:
            self._currentOption = None
    def __handleLongOptionWithoutEqual(self, token: str) -> None:
        matching_opts = self.__getMatchingLongOptions(token)
        if not matching_opts:
            self.__handleUnknownToken(self._currentToken)
        elif len(matching_opts) > 1 and not self._options.hasLongOption(token):
            raise AmbiguousOptionException(token, matching_opts)
        else:
            key = token if self._options.hasLongOption(token) else matching_opts[0]
            self.__handleOption(self._options.getOption(key))
    def __handleLongOptionWithEqual(self, token: str) -> None:
        pos = token.find('=')

        value = token[pos + 1:]
        opt = token[:pos]

        matching_opts = self.__getMatchingLongOptions(opt)
        if not matching_opts:
            self.__handleUnknownToken(self._currentToken)
        elif len(matching_opts) > 1 and not self._options.hasLongOption(opt):
            raise AmbiguousOptionException(opt, matching_opts)
        else:
            key = opt if self._options.hasLongOption(opt) else matching_opts[0]
            option = self._options.getOption(key)

            if option.acceptsArg():
                self.__handleOption(option)
                self._currentOption.addValueForProcessing(self.__stripLeadingAndTrailingQuotesDefaultOff(value))
                self._currentOption = None
            else:
                self.__handleUnknownToken(self._currentToken)
    def __handleLongOption(self, token: str) -> None:
        if '=' not in token:
            self.__handleLongOptionWithoutEqual(token)
        else:
            self.__handleLongOptionWithEqual(token)
    def __getMatchingLongOptions(self, token: str) -> typing.List[str]:
        if self.__allowPartialMatching:
            return self._options.getMatchingOptions(token)
        
        matches: typing.List[str] = []
        if self._options.hasLongOption(token):
            option = self._options.getOption(token)
            matches.append(option.getLongOpt())
        
        return matches
    def __getLongPrefix(self, token: str) -> str:
        t = Util.stripLeadingHyphens(token)

        opt = None
        for i in range(len(t) - 2, 1, -1):
            prefix = t[:i]
            if self._options.hasLongOption(prefix):
                opt = prefix
                break

        return opt
    def __checkRequiredArgs(self) -> None:
        if self._currentOption is not None and self._currentOption.requiresArg():
            raise MissingArgumentException.MissingArgumentException1(1, None, self._currentOption)
AT_DefaultParser = DefaultParser
class Builder:

    __stripLeadingAndTrailingQuotes: bool = False

    __allowPartialMatching: bool = True
    def setStripLeadingAndTrailingQuotes(self, stripLeadingAndTrailingQuotes: bool) -> Builder__DefaultParser:
        self.__stripLeadingAndTrailingQuotes = stripLeadingAndTrailingQuotes
        return self
    def setAllowPartialMatching(self, allowPartialMatching: bool) -> Builder__DefaultParser:
        self.__allowPartialMatching = allowPartialMatching
        return self
    def build(self) -> AT_DefaultParser:
        return AT_DefaultParser(1, self.__allowPartialMatching, self.__stripLeadingAndTrailingQuotes)
    def __init__(self) -> None:
        pass
Builder__DefaultParser = Builder

# ---- harness interface wrapper ----

_AT_WRAPPED = {}


def _register(value, adapter):
    _AT_WRAPPED[id(value)] = (value, adapter)
    return adapter


def _wrap(value, adapter_cls):
    if value is None:
        return None
    found = _AT_WRAPPED.get(id(value))
    if found is not None and found[0] is value:
        return found[1]
    adapter = adapter_cls.__new__(adapter_cls)
    adapter._at = value
    return _register(value, adapter)


def _strings(value):
    if value is None or isinstance(value, (str, list)):
        return value
    return list(value)


class Option:
    def __init__(self, opt, longOpt, hasArg, description):
        self._at = AT_Option(0, opt, longOpt, description, hasArg, None)
        _register(self._at, self)

    def getOpt(self):
        return self._at.getOpt()

    def getLongOpt(self):
        return self._at.getLongOpt()

    def hasArg(self):
        return self._at.hasArg()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def getValue(self):
        return self._at.getValue0()

    def getValues(self):
        return _strings(self._at.getValues())

    def getDescription(self):
        return self._at.getDescription()

    def setDescription(self, description):
        self._at.setDescription(description)

    def getArgName(self):
        return self._at.getArgName()

    def setArgName(self, argName):
        self._at.setArgName(argName)

    def hasLongOpt(self):
        return self._at.hasLongOpt()

    def hasOptionalArg(self):
        return self._at.hasOptionalArg()

    def setOptionalArg(self, optionalArg):
        self._at.setOptionalArg(optionalArg)

    def getArgs(self):
        return self._at.getArgs()

    def setArgs(self, num):
        self._at.setArgs(num)


class Options:
    def __init__(self):
        self._at = AT_Options()
        _register(self._at, self)

    def addOption(self, opt):
        return _wrap(self._at.addOption0(opt._at), Options)

    def hasOption(self, opt):
        return self._at.hasOption(opt)

    def getRequiredOptions(self):
        value = self._at.getRequiredOptions()
        if value is None:
            return None
        return [v if isinstance(v, str) else _wrap(v, OptionGroup) for v in value]

    def getMatchingOptions(self, opt):
        return _strings(self._at.getMatchingOptions(opt))

    def addOptionGroup(self, group):
        return _wrap(self._at.addOptionGroup(group._at), Options)


class DefaultParser:
    def __init__(self, allowPartialMatching):
        self._at = AT_DefaultParser(0, allowPartialMatching, None)
        _register(self._at, self)

    def parse(self, options, arguments, stopAtNonOption):
        return _wrap(self._at.parse1(options._at, list(arguments), stopAtNonOption), CommandLine)


class CommandLine:
    def hasOption(self, opt):
        return self._at.hasOption2(opt)

    def getOptionValue(self, opt):
        return self._at.getOptionValue4(opt)

    def getOptionValues(self, opt):
        return _strings(self._at.getOptionValues2(opt))

    def getArgs(self):
        return _strings(self._at.getArgs())


class OptionGroup:
    def __init__(self):
        self._at = AT_OptionGroup()
        _register(self._at, self)

    def addOption(self, option):
        return _wrap(self._at.addOption(option._at), OptionGroup)

    def getNames(self):
        return _strings(self._at.getNames())

    def getSelected(self):
        return self._at.getSelected()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def setSelected(self, option):
        self._at.setSelected(None if option is None else option._at)
