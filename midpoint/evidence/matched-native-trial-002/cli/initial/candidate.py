import copy

class ParseException(Exception):
    pass

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self._option = option

    @classmethod
    def UnrecognizedOptionException1(cls, message):
        return cls(message, None)

    def getOption(self):
        return self._option

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        msg = f"Ambiguous option: '{option}'  (could be: " + ", ".join(f"'{o}'" for o in matchingOptions) + ")"
        super().__init__(msg, option)
        self._matchingOptions = matchingOptions

    def getMatchingOptions(self):
        return self._matchingOptions

class AlreadySelectedException(ParseException):
    def __init__(self, message, group=None, option=None):
        super().__init__(message)
        self._group = group
        self._option = option

    @classmethod
    def AlreadySelectedException0(cls, message):
        return cls(message, None, None)

    @classmethod
    def AlreadySelectedException1(cls, group, option):
        msg = f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group.getSelected()}"
        return cls(msg, group, option)

    def getOption(self):
        return self._option

    def getOptionGroup(self):
        return self._group

class MissingArgumentException(ParseException):
    def __init__(self, constructorId, message, option):
        super().__init__(message)
        self._option = option if constructorId == 1 else None

    @classmethod
    def MissingArgumentException1(cls, constructorId, message, option):
        if constructorId == 1:
            return cls(constructorId, f"Missing argument for option: {option.getKey()}", option)
        return cls(constructorId, message, option)

    def getOption(self):
        return self._option

class MissingOptionException(ParseException):
    def __init__(self, constructorId, missingOptions, message):
        super().__init__(message)
        self._missingOptions = missingOptions if constructorId == 1 else None

    @classmethod
    def MissingOptionException1(cls, constructorId, missingOptions, message):
        if constructorId == 1:
            s = "" if len(missingOptions) == 1 else "s"
            msg = f"Missing required option{s}: " + ", ".join(str(o) for o in missingOptions)
            return cls(constructorId, missingOptions, msg)
        return cls(constructorId, missingOptions, message)

    def getMissingOptions(self):
        return self._missingOptions

class OptionValidator:
    @staticmethod
    def _is_valid_char(c):
        return c.isalnum() or c in ('_', '$')

    @staticmethod
    def _is_valid_opt(c):
        return OptionValidator._is_valid_char(c) or c in ('?', '@')

    @staticmethod
    def validate(option):
        if option is None:
            return None
        if len(option) == 1:
            ch = option[0]
            if not OptionValidator._is_valid_opt(ch):
                raise ValueError(f"Illegal option name '{ch}'")
        else:
            for ch in option:
                if not OptionValidator._is_valid_char(ch):
                    raise ValueError(f"The option '{option}' contains an illegal character : '{ch}'")
        return option

class Util:
    EMPTY_STRING_ARRAY = []

    @staticmethod
    def stripLeadingAndTrailingQuotes(s):
        if s is None:
            return None
        length = len(s)
        if length > 1 and s.startswith('"') and s.endswith('"') and s[1:-1].find('"') == -1:
            s = s[1:-1]
        return s

    @staticmethod
    def stripLeadingHyphens(str_val):
        if str_val is None:
            return None
        if str_val.startswith("--"):
            return str_val[2:]
        if str_val.startswith("-"):
            return str_val[1:]
        return str_val

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2

    def __init__(self, opt=None, longOpt=None, hasArg=False, description=None, constructorId=0, builder=None):
        if constructorId == -1:
            self._argName = None
            self._description = ""
            self._longOption = None
            self._argCount = 1
            self._option = None
            self._optionalArg = False
            self._required = False
            self._type = None
            self._valuesep = '\x00'
            self._values = []
        elif constructorId == 0:
            self._option = OptionValidator.validate(opt)
            self._longOption = longOpt
            self._argCount = 1 if hasArg else Option.UNINITIALIZED
            self._description = description
            self._argName = None
            self._optionalArg = False
            self._required = False
            self._type = str
            self._valuesep = '\x00'
            self._values = []
        else:
            self._argName = builder._argName
            self._description = builder._description
            self._longOption = builder._longOption
            self._argCount = builder._argCount
            self._option = builder._option
            self._optionalArg = builder._optionalArg
            self._required = builder._required
            self._type = builder._type
            self._valuesep = builder._valueSeparator
            self._values = []

    @classmethod
    def Option1(cls, option, description):
        return cls(opt=option, description=description, hasArg=False, constructorId=0)

    @classmethod
    def Option2(cls, option, hasArg, description):
        return cls(opt=option, description=description, hasArg=hasArg, constructorId=0)

    def acceptsArg(self):
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (
            self._argCount <= 0 or len(self._values) < self._argCount
        )

    def _add(self, value):
        if not self.acceptsArg():
            raise RuntimeError("Cannot add value, list full.")
        self._values.append(value)

    def addValueForProcessing(self, value):
        if self._argCount == Option.UNINITIALIZED:
            raise RuntimeError("NO_ARGS_ALLOWED")
        self._processValue(value)

    def _processValue(self, value):
        if self.hasValueSeparator():
            sep = self.getValueSeparator()
            index = value.find(sep)
            while index != -1:
                if len(self._values) == self._argCount - 1:
                    break
                self._add(value[:index])
                value = value[index + 1:]
                index = value.find(sep)
        self._add(value)

    def clearValues(self):
        self._values.clear()

    def __deepcopy__(self, memo):
        clone = Option.__new__(Option)
        memo[id(self)] = clone
        clone._option = self._option
        clone._longOption = self._longOption
        clone._argName = self._argName
        clone._description = self._description
        clone._required = self._required
        clone._optionalArg = self._optionalArg
        clone._argCount = self._argCount
        clone._type = self._type
        clone._values = list(self._values)
        clone._valuesep = self._valuesep
        return clone

    def clone(self):
        return copy.deepcopy(self)

    def __eq__(self, other):
        if self is other:
            return True
        if not isinstance(other, Option):
            return False
        return self._longOption == other._longOption and self._option == other._option

    def __hash__(self):
        return hash((self._longOption, self._option))

    def getArgName(self):
        return self._argName

    def setArgName(self, argName):
        self._argName = argName

    def getArgs(self):
        return self._argCount

    def setArgs(self, num):
        self._argCount = num

    def getDescription(self):
        return self._description

    def setDescription(self, description):
        self._description = description

    def getId(self):
        return ord(self.getKey()[0])

    def getKey(self):
        return self._longOption if self._option is None else self._option

    def getLongOpt(self):
        return self._longOption

    def setLongOpt(self, longOpt):
        self._longOption = longOpt

    def getOpt(self):
        return self._option

    def getType(self):
        return self._type

    def setType0(self, type_):
        self._type = type_

    def getValue(self):
        return self.getValue0()

    def getValue0(self):
        return None if not self._values else self._values[0]

    def getValue1(self, index):
        return None if not self._values else self._values[index]

    def getValue2(self, defaultValue):
        val = self.getValue0()
        return val if val is not None else defaultValue

    def getValues(self):
        return list(self._values) if self._values else None

    def getValueSeparator(self):
        return self._valuesep

    def setValueSeparator(self, sep):
        self._valuesep = sep

    def getValuesList(self):
        return self._values

    def hasArg(self):
        return self._argCount > 0 or self._argCount == Option.UNLIMITED_VALUES

    def hasArgName(self):
        return bool(self._argName)

    def hasArgs(self):
        return self._argCount > 1 or self._argCount == Option.UNLIMITED_VALUES

    def hasLongOpt(self):
        return self._longOption is not None

    def hasOptionalArg(self):
        return self._optionalArg

    def setOptionalArg(self, optionalArg):
        self._optionalArg = optionalArg

    def hasValueSeparator(self):
        return ord(self._valuesep) > 0 if isinstance(self._valuesep, str) else self._valuesep > 0

    def isRequired(self):
        return self._required

    def setRequired(self, required):
        self._required = required

    def requiresArg(self):
        if self._optionalArg:
            return False
        if self._argCount == Option.UNLIMITED_VALUES:
            return len(self._values) == 0
        return self.acceptsArg()

class OptionGroup:
    def __init__(self):
        self._optionMap = {}
        self._selected = None
        self._required = False

    def addOption(self, option):
        self._optionMap[option.getKey()] = option
        return self

    def getNames(self):
        return sorted(list(self._optionMap.keys()))

    def getOptions(self):
        return list(self._optionMap.values())

    def getSelected(self):
        return self._selected

    def isRequired(self):
        return self._required

    def setRequired(self, required):
        self._required = required

    def setSelected(self, option):
        if option is None:
            self._selected = None
            return
        if self._selected is not None and self._selected != option.getKey():
            raise AlreadySelectedException.AlreadySelectedException1(self, option)
        self._selected = option.getKey()

class Options:
    def __init__(self):
        self._shortOpts = {}
        self._longOpts = {}
        self._requiredOpts = []
        self._optionGroups = {}

    def addOption(self, opt):
        return self.addOption0(opt)

    def addOption0(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt():
            self._longOpts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key in self._requiredOpts:
                self._requiredOpts.remove(key)
            self._requiredOpts.append(key)
        self._shortOpts[key] = opt
        return self

    def addOption1(self, opt, hasArg, description):
        self.addOption3(opt, None, hasArg, description)
        return self

    def addOption2(self, opt, description):
        self.addOption3(opt, None, False, description)
        return self

    def addOption3(self, opt, longOpt, hasArg, description):
        self.addOption0(Option(opt, longOpt, hasArg, description))
        return self

    def addOptionGroup(self, group):
        if group.isRequired():
            self._requiredOpts.append(group)
        for option in group.getOptions():
            option.setRequired(False)
            self.addOption0(option)
            self._optionGroups[option.getKey()] = group
        return self

    def addRequiredOption(self, opt, longOpt, hasArg, description):
        option = Option(opt, longOpt, hasArg, description)
        option.setRequired(True)
        self.addOption0(option)
        return self

    def getMatchingOptions(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        matchingOpts = []
        if opt in self._longOpts:
            return [opt]
        for longOpt in self._longOpts.keys():
            if longOpt.startswith(opt):
                matchingOpts.append(longOpt)
        return matchingOpts

    def getOption(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        if opt in self._shortOpts:
            return self._shortOpts[opt]
        return self._longOpts.get(opt)

    def getOptionGroup(self, opt):
        return self._optionGroups.get(opt.getKey())

    def getOptionGroups(self):
        return set(self._optionGroups.values())

    def getOptions(self):
        return list(self.helpOptions())

    def getRequiredOptions(self):
        return self._requiredOpts

    def hasLongOption(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        return opt in self._longOpts

    def hasOption(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        return opt in self._shortOpts or opt in self._longOpts

    def hasShortOption(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        return opt in self._shortOpts

    def helpOptions(self):
        return list(self._shortOpts.values())

class CommandLine:
    def __init__(self):
        self._args = []
        self._options = []

    def addArg(self, arg):
        self._args.append(arg)

    def addOption(self, opt):
        self._options.append(opt)

    def getArgList(self):
        return self._args

    def getArgs(self):
        return list(self._args)

    def getOptions(self):
        return list(self._options)

    def getOptionValue(self, opt):
        return self.getOptionValue4(opt)

    def getOptionValue0(self, opt):
        return self.getOptionValue4(str(opt))

    def getOptionValue1(self, opt, defaultValue):
        return self.getOptionValue5(str(opt), defaultValue)

    def getOptionValue2(self, option):
        if option is None:
            return None
        values = self.getOptionValues1(option)
        return values[0] if values else None

    def getOptionValue3(self, option, defaultValue):
        answer = self.getOptionValue2(option)
        return answer if answer is not None else defaultValue

    def getOptionValue4(self, opt):
        return self.getOptionValue2(self._resolveOption(opt))

    def getOptionValue5(self, opt, defaultValue):
        return self.getOptionValue3(self._resolveOption(opt), defaultValue)

    def getOptionValues(self, opt):
        return self.getOptionValues2(opt)

    def getOptionValues0(self, opt):
        return self.getOptionValues2(str(opt))

    def getOptionValues1(self, option):
        values = []
        for processedOption in self._options:
            if processedOption == option:
                values.extend(processedOption.getValuesList())
        return list(values) if values else None

    def getOptionValues2(self, opt):
        return self.getOptionValues1(self._resolveOption(opt))

    def hasOption(self, opt):
        return self.hasOption2(opt)

    def hasOption0(self, opt):
        return self.hasOption2(str(opt))

    def hasOption1(self, opt):
        return opt in self._options

    def hasOption2(self, opt):
        return self.hasOption1(self._resolveOption(opt))

    def _resolveOption(self, opt):
        opt = Util.stripLeadingHyphens(opt)
        for option in self._options:
            if opt == option.getOpt() or opt == option.getLongOpt():
                return option
        return None

class DefaultParser:
    def __init__(self, allowPartialMatching=True, stripLeadingAndTrailingQuotes=None, constructorId=1):
        if constructorId == 0:
            self._allowPartialMatching = allowPartialMatching
            self._stripLeadingAndTrailingQuotes = None
        elif constructorId == 1:
            self._allowPartialMatching = allowPartialMatching
            self._stripLeadingAndTrailingQuotes = stripLeadingAndTrailingQuotes
        else:
            self._allowPartialMatching = True
            self._stripLeadingAndTrailingQuotes = None
        self.cmd = None
        self.options = None
        self.stopAtNonOption = False
        self.currentToken = None
        self.currentOption = None
        self.skipParsing = False
        self.expectedOpts = []

    def parse(self, options, arguments, stopAtNonOption=False):
        return self.parse3(options, arguments, None, stopAtNonOption)

    def parse0(self, options, arguments):
        return self.parse2(options, arguments, None)

    def parse1(self, options, arguments, stopAtNonOption):
        return self.parse3(options, arguments, None, stopAtNonOption)

    def parse2(self, options, arguments, properties):
        return self.parse3(options, arguments, properties, False)

    def parse3(self, options, arguments, properties, stopAtNonOption):
        self.options = options
        self.stopAtNonOption = stopAtNonOption
        self.skipParsing = False
        self.currentOption = None
        self.expectedOpts = list(options.getRequiredOptions())
        for group in options.getOptionGroups():
            group.setSelected(None)
        self.cmd = CommandLine()
        if arguments is not None:
            for argument in arguments:
                self._handleToken(argument)
        self._checkRequiredArgs()
        self._handleProperties(properties)
        self._checkRequiredOptions()
        return self.cmd

    def _checkRequiredArgs(self):
        if self.currentOption is not None and self.currentOption.requiresArg():
            raise MissingArgumentException.MissingArgumentException1(1, None, self.currentOption)

    def _checkRequiredOptions(self):
        if self.expectedOpts:
            raise MissingOptionException.MissingOptionException1(1, self.expectedOpts, None)

    def _getLongPrefix(self, token):
        t = Util.stripLeadingHyphens(token)
        opt = None
        for i in range(len(t) - 2, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix):
                opt = prefix
                break
        return opt

    def _getMatchingLongOptions(self, token):
        if self._allowPartialMatching:
            return self.options.getMatchingOptions(token)
        matches = []
        if self.options.hasLongOption(token):
            option = self.options.getOption(token)
            matches.append(option.getLongOpt())
        return matches

    def _handleConcatenatedOptions(self, token):
        for i in range(1, len(token)):
            ch = token[i]
            if not self.options.hasOption(ch):
                self._handleUnknownToken(token[i:] if self.stopAtNonOption and i > 1 else token)
                break
            self._handleOption(self.options.getOption(ch))
            if self.currentOption is not None and len(token) != i + 1:
                self.currentOption.addValueForProcessing(
                    self._stripLeadingAndTrailingQuotesDefaultOff(token[i + 1:])
                )
                break

    def _handleLongOption(self, token):
        if '=' not in token:
            self._handleLongOptionWithoutEqual(token)
        else:
            self._handleLongOptionWithEqual(token)

    def _handleLongOptionWithEqual(self, token):
        pos = token.find('=')
        value = token[pos + 1:]
        opt = token[:pos]
        matchingOpts = self._getMatchingLongOptions(opt)
        if not matchingOpts:
            self._handleUnknownToken(self.currentToken)
        elif len(matchingOpts) > 1 and not self.options.hasLongOption(opt):
            raise AmbiguousOptionException(opt, matchingOpts)
        else:
            key = opt if self.options.hasLongOption(opt) else matchingOpts[0]
            option = self.options.getOption(key)
            if option.acceptsArg():
                self._handleOption(option)
                self.currentOption.addValueForProcessing(self._stripLeadingAndTrailingQuotesDefaultOff(value))
                self.currentOption = None
            else:
                self._handleUnknownToken(self.currentToken)

    def _handleLongOptionWithoutEqual(self, token):
        matchingOpts = self._getMatchingLongOptions(token)
        if not matchingOpts:
            self._handleUnknownToken(self.currentToken)
        elif len(matchingOpts) > 1 and not self.options.hasLongOption(token):
            raise AmbiguousOptionException(token, matchingOpts)
        else:
            key = token if self.options.hasLongOption(token) else matchingOpts[0]
            self._handleOption(self.options.getOption(key))

    def _handleOption(self, option):
        self._checkRequiredArgs()
        option = option.clone()
        self._updateRequiredOptions(option)
        self.cmd.addOption(option)
        if option.hasArg():
            self.currentOption = option
        else:
            self.currentOption = None

    def _handleProperties(self, properties):
        if properties is None:
            return
        for option in properties.keys():
            opt = self.options.getOption(option)
            if opt is None:
                raise UnrecognizedOptionException("Default option wasn't defined", option)
            group = self.options.getOptionGroup(opt)
            selected = group is not None and group.getSelected() is not None
            if not self.cmd.hasOption2(option) and not selected:
                value = properties[option]
                if opt.hasArg():
                    if opt.getValues() is None or len(opt.getValues()) == 0:
                        opt.addValueForProcessing(self._stripLeadingAndTrailingQuotesDefaultOff(value))
                elif value.lower() not in ("yes", "true", "1"):
                    continue
                self._handleOption(opt)
                self.currentOption = None

    def _handleShortAndLongOption(self, token):
        t = Util.stripLeadingHyphens(token)
        pos = t.find('=')
        if len(t) == 1:
            if self.options.hasShortOption(t):
                self._handleOption(self.options.getOption(t))
            else:
                self._handleUnknownToken(token)
        elif pos == -1:
            if self.options.hasShortOption(t):
                self._handleOption(self.options.getOption(t))
            elif self._getMatchingLongOptions(t):
                self._handleLongOptionWithoutEqual(token)
            else:
                opt = self._getLongPrefix(t)
                if opt is not None and self.options.getOption(opt).acceptsArg():
                    self._handleOption(self.options.getOption(opt))
                    self.currentOption.addValueForProcessing(self._stripLeadingAndTrailingQuotesDefaultOff(t[len(opt):]))
                    self.currentOption = None
                elif self._isJavaProperty(t):
                    self._handleOption(self.options.getOption(t[0]))
                    self.currentOption.addValueForProcessing(self._stripLeadingAndTrailingQuotesDefaultOff(t[1:]))
                    self.currentOption = None
                else:
                    self._handleConcatenatedOptions(token)
        else:
            opt = t[:pos]
            value = t[pos + 1:]
            if len(opt) == 1:
                option = self.options.getOption(opt)
                if option is not None and option.acceptsArg():
                    self._handleOption(option)
                    self.currentOption.addValueForProcessing(value)
                    self.currentOption = None
                else:
                    self._handleUnknownToken(token)
            elif self._isJavaProperty(opt):
                self._handleOption(self.options.getOption(opt[0]))
                self.currentOption.addValueForProcessing(opt[1:])
                self.currentOption.addValueForProcessing(value)
                self.currentOption = None
            else:
                self._handleLongOptionWithEqual(token)

    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing:
            self.cmd.addArg(token)
        elif token == "--":
            self.skipParsing = True
        elif self.currentOption is not None and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.addValueForProcessing(self._stripLeadingAndTrailingQuotesDefaultOn(token))
        elif token.startswith("--"):
            self._handleLongOption(token)
        elif token.startswith("-") and token != "-":
            self._handleShortAndLongOption(token)
        else:
            self._handleUnknownToken(token)
        if self.currentOption is not None and not self.currentOption.acceptsArg():
            self.currentOption = None

    def _handleUnknownToken(self, token):
        if token.startswith("-") and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException(f"Unrecognized option: {token}", token)
        self.cmd.addArg(token)
        if self.stopAtNonOption:
            self.skipParsing = True

    def _isArgument(self, token):
        return not self._isOption(token) or self._isNegativeNumber(token)

    def _isJavaProperty(self, token):
        opt = token[0]
        option = self.options.getOption(opt)
        return option is not None and (option.getArgs() >= 2 or option.getArgs() == Option.UNLIMITED_VALUES)

    def _isLongOption(self, token):
        if token is None or not token.startswith("-") or len(token) == 1:
            return False
        pos = token.find("=")
        t = token[:pos] if pos != -1 else token
        if self._getMatchingLongOptions(t):
            return True
        if self._getLongPrefix(token) is not None and not token.startswith("--"):
            return True
        return False

    def _isNegativeNumber(self, token):
        try:
            float(token)
            return True
        except ValueError:
            return False

    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)

    def _isShortOption(self, token):
        if token is None or not token.startswith("-") or len(token) == 1:
            return False
        pos = token.find("=")
        optName = token[1:pos] if pos != -1 else token[1:]
        if self.options.hasShortOption(optName):
            return True
        return bool(optName) and self.options.hasShortOption(optName[0])

    def _stripLeadingAndTrailingQuotesDefaultOff(self, token):
        if self._stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token

    def _stripLeadingAndTrailingQuotesDefaultOn(self, token):
        if self._stripLeadingAndTrailingQuotes is None or self._stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token

    def _updateRequiredOptions(self, option):
        if option.isRequired():
            key = option.getKey()
            if key in self.expectedOpts:
                self.expectedOpts.remove(key)
        if self.options.getOptionGroup(option) is not None:
            group = self.options.getOptionGroup(option)
            if group.isRequired():
                if group in self.expectedOpts:
                    self.expectedOpts.remove(group)
            group.setSelected(option)
