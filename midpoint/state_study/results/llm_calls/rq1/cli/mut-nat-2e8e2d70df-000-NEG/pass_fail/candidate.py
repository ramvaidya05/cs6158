import copy

class ParseException(Exception):
    def __init__(self, message_or_e=None):
        super().__init__(message_or_e)
    @staticmethod
    def wrap(e):
        if isinstance(e, UnsupportedOperationException):
            raise e
        if isinstance(e, ParseException):
            return e
        return ParseException(e)

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option
    def getOption(self):
        return self.option

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        super().__init__(_AmbiguousOptionException_createMessage(option, matchingOptions), option)
        self.matchingOptions = list(matchingOptions)
    def getMatchingOptions(self):
        return self.matchingOptions

def _AmbiguousOptionException_createMessage(option, matchingOptions):
    buf = ["Ambiguous option: '", option, "'  (could be: "]
    it = iter(matchingOptions)
    for i, opt in enumerate(it):
        if i > 0:
            buf.append(", ")
        buf.append("'")
        buf.append(opt)
        buf.append("'")
    buf.append(")")
    return "".join(buf)

class MissingArgumentException(ParseException):
    def __init__(self, option_or_message):
        if isinstance(option_or_message, Option):
            super().__init__("Missing argument for option: " + option_or_message.getKey())
            self.option = option_or_message
        else:
            super().__init__(option_or_message)
            self.option = None
    def getOption(self):
        return self.option

class MissingOptionException(ParseException):
    def __init__(self, missingOptions_or_message):
        if isinstance(missingOptions_or_message, list):
            super().__init__(_MissingOptionException_createMessage(missingOptions_or_message))
            self.missingOptions = missingOptions_or_message
        else:
            super().__init__(missingOptions_or_message)
            self.missingOptions = None
    def getMissingOptions(self):
        return self.missingOptions

def _MissingOptionException_createMessage(missingOptions):
    buf = ["Missing required option", "" if len(missingOptions) == 1 else "s", ": "]
    for i, opt in enumerate(missingOptions):
        if i > 0:
            buf.append(", ")
        buf.append(str(opt))
    return "".join(buf)

class AlreadySelectedException(ParseException):
    def __init__(self, group_or_message, option=None):
        if option is not None:
            super().__init__(f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group_or_message.getSelected()}'")
            self.group = group_or_message
            self.option = option
        else:
            super().__init__(group_or_message)
            self.group = None
            self.option = None
    def getOption(self):
        return self.option
    def getOptionGroup(self):
        return self.group

class UnsupportedOperationException(Exception):
    pass

class Char:
    APOS = "'"
    CR = "\r"
    EQUAL = "="
    LF = "\n"
    SP = " "
    TAB = "\t"

class Util:
    EMPTY_STRING_ARRAY = []
    @staticmethod
    def isEmpty(obj):
        if obj is None:
            return True
        if isinstance(obj, list):
            return len(obj) == 0
        if isinstance(obj, str):
            return len(obj) == 0
        return False
    @staticmethod
    def stripLeadingAndTrailingQuotes(str_):
        if Util.isEmpty(str_):
            return str_
        length = len(str_)
        if length > 1 and str_.startswith('"') and str_.endswith('"') and str_[1:-1].find('"') == -1:
            return str_[1:-1]
        return str_
    @staticmethod
    def stripLeadingHyphens(str_):
        if Util.isEmpty(str_):
            return str_
        if str_.startswith("--"):
            return str_[2:]
        if str_.startswith("-"):
            return str_[1:]
        return str_

class OptionValidator:
    ADDITIONAL_OPTION_CHARS = ['?', '@']
    ADDITIONAL_LONG_CHARS = ['-']
    @staticmethod
    def isValidChar(c):
        return c.isalnum() or c == '_' or c == '$' or c in OptionValidator.ADDITIONAL_LONG_CHARS
    @staticmethod
    def isValidOpt(c):
        return c.isalnum() or c == '_' or c == '$' or c in OptionValidator.ADDITIONAL_OPTION_CHARS
    @staticmethod
    def validate(option):
        if option is None:
            return None
        if not option:
            raise ValueError("Empty option name.")
        ch0 = option[0]
        if not OptionValidator.isValidOpt(ch0):
            raise ValueError(f"Illegal option name '{ch0}'.")
        if len(option) > 1:
            for i in range(1, len(option)):
                ch = option[i]
                if not OptionValidator.isValidChar(ch):
                    raise ValueError(f"The option '{option}' contains an illegal character : '{ch}'.")
        return option

class Converter:
    DEFAULT = lambda s: s

class TypeHandler:
    _DEFAULT = None
    def __init__(self, converterMap=None):
        self.converterMap = converterMap if converterMap is not None else {}
    @staticmethod
    def getDefault():
        if TypeHandler._DEFAULT is None:
            TypeHandler._DEFAULT = TypeHandler()
        return TypeHandler._DEFAULT
    def getConverter(self, clazz):
        return self.converterMap.get(clazz, Converter.DEFAULT)

class DeprecatedAttributes:
    DEFAULT = None
    def __init__(self, description, since, forRemoval):
        self.description = description if description is not None else ""
        self.since = since if since is not None else ""
        self.forRemoval = forRemoval
    def getDescription(self):
        return self.description
    def getSince(self):
        return self.since
    def isForRemoval(self):
        return self.forRemoval
    def __str__(self):
        builder = ["Deprecated"]
        if self.forRemoval:
            builder.append(" for removal")
        if self.since:
            builder.append(" since ")
            builder.append(self.since)
        if self.description:
            builder.append(": ")
            builder.append(self.description)
        return "".join(builder)
DeprecatedAttributes.DEFAULT = DeprecatedAttributes("", "", False)

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    def __init__(self, option, longOption_or_description, hasArg=None, description=None):
        if hasArg is None and description is None:
            self.deprecated = None
            self.option = OptionValidator.validate(option)
            self.longOption = None
            self.argCount = Option.UNINITIALIZED
            self.description = longOption_or_description
        else:
            self.deprecated = None
            self.option = OptionValidator.validate(option)
            self.longOption = longOption_or_description
            self.argCount = 1 if hasArg else Option.UNINITIALIZED
            self.description = description
        self.argName = None
        self.optionalArg = False
        self.required = False
        self.since = None
        self.type = str
        self.values = []
        self.valueSeparator = '\0'
        self.converter = None

    def acceptsArg(self):
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self):
        if self.optionalArg:
            return False
        if self.argCount == Option.UNLIMITED_VALUES:
            return not self.values
        return self.acceptsArg()
    def _add(self, value):
        if not self.acceptsArg():
            raise ValueError("Cannot add value, list full.")
        self.values.append(value)
    def processValue(self, value):
        if self.argCount == Option.UNINITIALIZED:
            raise ValueError("NO_ARGS_ALLOWED")
        add = value
        if self.valueSeparator != '\0':
            sep = self.valueSeparator
            while sep in add:
                if self.argCount > 0 and len(self.values) == self.argCount - 1:
                    break
                idx = add.find(sep)
                self._add(add[:idx])
                add = add[idx+1:]
        self._add(add)
    def clearValues(self):
        self.values.clear()
    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def setLongOpt(self, longOpt): self.longOption = longOpt
    def hasLongOpt(self): return self.longOption is not None
    def getKey(self): return self.option if self.option is not None else self.longOption
    def getDescription(self): return self.description
    def setDescription(self, description): self.description = description
    def isRequired(self): return self.required
    def setRequired(self, required): self.required = required
    def getArgName(self): return self.argName
    def setArgName(self, argName): self.argName = argName
    def hasArgName(self): return self.argName is not None and len(self.argName) > 0
    def hasArg(self): return self.argCount > 0 or self.argCount == Option.UNLIMITED_VALUES
    def hasArgs(self): return self.argCount > 1 or self.argCount == Option.UNLIMITED_VALUES
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, optionalArg): self.optionalArg = optionalArg
    def getValueSeparator(self): return self.valueSeparator
    def setValueSeparator(self, sep): self.valueSeparator = sep
    def hasValueSeparator(self): return ord(self.valueSeparator) > 0
    def getType(self): return self.type
    def setType(self, type_): self.type = type_
    def isDeprecated(self): return self.deprecated is not None
    def getDeprecated(self): return self.deprecated
    def getConverter(self): return self.converter if self.converter is not None else TypeHandler.getDefault().getConverter(self.type)
    def setConverter(self, converter): self.converter = converter
    def getValue(self, index_or_default=0):
        if isinstance(index_or_default, str):
            v = self.getValue(0)
            return v if v is not None else index_or_default
        return self.values[index_or_default] if self.values and 0 <= index_or_default < len(self.values) else None
    def getValues(self): return self.values if self.values else None
    def getValuesList(self): return self.values
    def clone(self):
        res = copy.copy(self)
        res.values = list(self.values)
        return res
    def __eq__(self, other):
        if self is other: return True
        if not isinstance(other, Option): return False
        return self.option == other.option and self.longOption == other.longOption
    def __hash__(self):
        return hash((self.option, self.longOption))
    def toDeprecatedString(self):
        if not self.isDeprecated(): return ""
        buf = ["Option '", self.option, "'"]
        if self.longOption: buf.extend(["'", self.longOption, "'"])
        buf.extend([": ", str(self.deprecated)])
        return "".join(buf)

class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, option):
        self.optionMap[option.getKey()] = option
        return self
    def getNames(self): return sorted(list(self.optionMap.keys()))
    def getOptions(self): return list(self.optionMap.values())
    def getSelected(self): return self.selected
    def setSelected(self, option):
        if option is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != option.getKey():
            raise AlreadySelectedException(self, option)
        self.selected = option.getKey()
    def isRequired(self): return self.required
    def setRequired(self, required): self.required = required
    def isSelected(self): return self.selected is not None

class Options:
    def __init__(self):
        self.shortOpts = {}
        self.longOpts = {}
        self.requiredOpts = []
        self.optionGroups = {}
    def addOption(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt():
            self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key in self.requiredOpts:
                self.requiredOpts.remove(key)
            self.requiredOpts.append(key)
        self.shortOpts[key] = opt
        return self
    def addOptionGroup(self, group):
        if group.isRequired():
            self.requiredOpts.append(group)
        for option in group.getOptions():
            option.setRequired(False)
            self.addOption(option)
            self.optionGroups[option.getKey()] = group
        return self
    def getOptionGroups(self):
        return list(set(self.optionGroups.values()))
    def getOptions(self): return list(self.shortOpts.values())
    def getRequiredOptions(self): return self.requiredOpts
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean, self.longOpts.get(clean))
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def hasShortOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.shortOpts
    def hasLongOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.longOpts
    def getMatchingOptions(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        if clean in self.longOpts:
            return [clean]
        return [lo for lo in self.longOpts if lo.startswith(clean)]
    def getOptionGroup(self, opt): return self.optionGroups.get(opt.getKey())

class CommandLine:
    def __init__(self, args=None, options=None, deprecatedHandler=None):
        self.args = args if args is not None else []
        self.options = options if options is not None else []
        self.deprecatedHandler = deprecatedHandler
    def addArg(self, arg):
        if arg is not None: self.args.append(arg)
    def addOption(self, opt):
        if opt is not None: self.options.append(opt)
    def getArgs(self): return self.args
    def getOptionValues(self, opt):
        option = self._resolveOption(opt) if isinstance(opt, str) else opt
        if isinstance(option, OptionGroup):
            if not option.isSelected(): return None
            return self.getOptionValues(option.getSelected())
        if option is None: return None
        values = []
        for processedOption in self.options:
            if processedOption == option:
                if processedOption.isDeprecated(): self._handleDeprecated(processedOption)
                values.extend(processedOption.getValuesList())
        return values if values else None
    def getOptionValue(self, opt, defaultValue=None):
        values = self.getOptionValues(opt)
        res = values[0] if values else None
        if res is not None: return res
        return defaultValue() if callable(defaultValue) else defaultValue
    def hasOption(self, opt):
        option = self._resolveOption(opt) if isinstance(opt, str) else opt
        if isinstance(option, OptionGroup):
            if not option.isSelected(): return False
            return self.hasOption(option.getSelected())
        result = option in self.options
        if result and option.isDeprecated(): self._handleDeprecated(option)
        return result
    def _handleDeprecated(self, option):
        if self.deprecatedHandler: self.deprecatedHandler(option)
    def _resolveOption(self, opt):
        actual = Util.stripLeadingHyphens(opt)
        if actual:
            for option in self.options:
                if actual == option.getOpt() or actual == option.getLongOpt():
                    return option
        return None

class DefaultParser:
    def __init__(self, allowPartialMatching=True, stripLeadingAndTrailingQuotes=None, deprecatedHandler=None):
        self.allowPartialMatching = allowPartialMatching
        self.stripLeadingAndTrailingQuotes = stripLeadingAndTrailingQuotes
        self.deprecatedHandler = deprecatedHandler
    def parse(self, options, arguments, stopAtNonOption=False):
        self.options = options
        self.stopAtNonOption = stopAtNonOption
        self.skipParsing = False
        self.currentOption = None
        self.expectedOpts = list(options.getRequiredOptions())
        for group in options.getOptionGroups():
            group.setSelected(None)
        self.cmd = CommandLine(deprecatedHandler=self.deprecatedHandler)
        if arguments:
            for argument in arguments:
                self._handleToken(argument)
        self._checkRequiredArgs()
        self._checkRequiredOptions()
        return self.cmd
    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing: self.cmd.addArg(token)
        elif token == "--": self.skipParsing = True
        elif self.currentOption and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.processValue(self._stripQuotes(token, True))
        elif token.startswith("--"): self._handleLongOption(token)
        elif token.startswith("-") and token != "-": self._handleShortAndLongOption(token)
        else: self._handleUnknownToken(token)
        if self.currentOption and not self.currentOption.acceptsArg():
            self.currentOption = None
    def _isArgument(self, token):
        return not self._isOption(token) or self._isNegativeNumber(token)
    def _isNegativeNumber(self, token):
        try:
            float(token)
            return True
        except: return False
    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)
    def _isShortOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        optName = token[1:pos] if pos != -1 else token[1:]
        if self.options.hasShortOption(optName): return True
        return len(optName) > 0 and self.options.hasShortOption(optName[0])
    def _isLongOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        t = token[:pos] if pos != -1 else token
        if self._getMatchingLongOptions(t): return True
        if self._getLongPrefix(token) and not token.startswith("--"): return True
        return False
    def _getMatchingLongOptions(self, token):
        if self.allowPartialMatching: return self.options.getMatchingOptions(token)
        res = []
        if self.options.hasLongOption(token): res.append(self.options.getOption(token).getLongOpt())
        return res
    def _getLongPrefix(self, token):
        t = Util.stripLeadingHyphens(token)
        for i in range(len(t) - 2, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix): return prefix
        return None
    def _handleUnknownToken(self, token):
        if token.startswith("-") and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException("Unrecognized option: " + token, token)
        self.cmd.addArg(token)
        if self.stopAtNonOption: self.skipParsing = True
    def _handleLongOption(self, token):
        pos = token.find("=")
        if pos == -1: self._handleLongOptionWithoutEqual(token)
        else: self._handleLongOptionWithEqual(token)
    def _handleLongOptionWithoutEqual(self, token):
        matchingOpts = self._getMatchingLongOptions(token)
        if not matchingOpts: self._handleUnknownToken(self.currentToken)
        elif len(matchingOpts) > 1 and not self.options.hasLongOption(token):
            raise AmbiguousOptionException(token, matchingOpts)
        else:
            key = token if self.options.hasLongOption(token) else matchingOpts[0]
            self._handleOption(self.options.getOption(key))
    def _handleLongOptionWithEqual(self, token):
        pos = token.find("=")
        value, opt = token[pos+1:], token[:pos]
        matchingOpts = self._getMatchingLongOptions(opt)
        if not matchingOpts: self._handleUnknownToken(self.currentToken)
        elif len(matchingOpts) > 1 and not self.options.hasLongOption(opt):
            raise AmbiguousOptionException(opt, matchingOpts)
        else:
            key = opt if self.options.hasLongOption(opt) else matchingOpts[0]
            option = self.options.getOption(key)
            if option.acceptsArg():
                self._handleOption(option)
                self.currentOption.processValue(self._stripQuotes(value, False))
                self.currentOption = None
            else: self._handleUnknownToken(self.currentToken)
    def _handleShortAndLongOption(self, hyphenToken):
        token = Util.stripLeadingHyphens(hyphenToken)
        pos = token.find("=")
        if len(token) == 1:
            if self.options.hasShortOption(token): self._handleOption(self.options.getOption(token))
            else: self._handleUnknownToken(hyphenToken)
        elif pos == -1:
            if self.options.hasShortOption(token): self._handleOption(self.options.getOption(token))
            elif self._getMatchingLongOptions(token): self._handleLongOptionWithoutEqual(hyphenToken)
            else:
                opt = self._getLongPrefix(token)
                if opt and self.options.getOption(opt).acceptsArg():
                    self._handleOption(self.options.getOption(opt))
                    self.currentOption.processValue(self._stripQuotes(token[len(opt):], False))
                    self.currentOption = None
                elif self._isJavaProperty(token):
                    self._handleOption(self.options.getOption(token[0]))
                    self.currentOption.processValue(self._stripQuotes(token[1:], False))
                    self.currentOption = None
                else: self._handleConcatenatedOptions(hyphenToken)
        else:
            opt, value = token[:pos], token[pos+1:]
            if len(opt) == 1:
                option = self.options.getOption(opt)
                if option and option.acceptsArg():
                    self._handleOption(option)
                    self.currentOption.processValue(value)
                    self.currentOption = None
                else: self._handleUnknownToken(hyphenToken)
            elif self._isJavaProperty(opt):
                self._handleOption(self.options.getOption(opt[0]))
                self.currentOption.processValue(opt[1:])
                self.currentOption.processValue(value)
                self.currentOption = None
            else: self._handleLongOptionWithEqual(hyphenToken)
    def _isJavaProperty(self, token):
        opt = token[0] if token else None
        option = self.options.getOption(opt)
        return option and (option.getArgs() >= 2 or option.getArgs() == Option.UNLIMITED_VALUES)
    def _handleConcatenatedOptions(self, token):
        for i in range(1, len(token)):
            ch = token[i]
            if not self.options.hasOption(ch):
                self._handleUnknownToken(token[i:] if self.stopAtNonOption and i > 1 else token)
                break
            self._handleOption(self.options.getOption(ch))
            if self.currentOption and len(token) != i + 1:
                self.currentOption.processValue(self._stripQuotes(token[i+1:], False))
                break
    def _handleOption(self, option):
        self._checkRequiredArgs()
        copy_ = option.clone()
        self._updateRequiredOptions(copy_)
        self.cmd.addOption(copy_)
        self.currentOption = copy_ if copy_.hasArg() else None
    def _updateRequiredOptions(self, option):
        if option.isRequired() and option.getKey() in self.expectedOpts:
            self.expectedOpts.remove(option.getKey())
        group = self.options.getOptionGroup(option)
        if group:
            if group.isRequired() and group in self.expectedOpts:
                self.expectedOpts.remove(group)
            group.setSelected(option)
    def _checkRequiredArgs(self):
        if self.currentOption and self.currentOption.requiresArg():
            if self._isJavaProperty(self.currentOption.getKey()) and len(self.currentOption.getValuesList()) == 1: return
            raise MissingArgumentException(self.currentOption)
    def _checkRequiredOptions(self):
        if self.expectedOpts: raise MissingOptionException(self.expectedOpts)
    def _stripQuotes(self, token, defaultOn):
        if defaultOn:
            if self.stripLeadingAndTrailingQuotes is None or self.stripLeadingAndTrailingQuotes: return Util.stripLeadingAndTrailingQuotes(token)
        else:
            if self.stripLeadingAndTrailingQuotes: return Util.stripLeadingAndTrailingQuotes(token)
        return token