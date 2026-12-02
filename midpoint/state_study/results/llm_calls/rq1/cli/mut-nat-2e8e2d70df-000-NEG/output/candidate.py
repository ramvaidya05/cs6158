import copy

class ParseException(Exception):
    @staticmethod
    def wrap(e):
        if isinstance(e, UnsupportedOperationException):
            raise e
        if isinstance(e, ParseException):
            return e
        return ParseException(e)

    def __init__(self, message_or_e):
        super().__init__(message_or_e)
        self.message = str(message_or_e)

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option
    def getOption(self):
        return self.option

class AmbiguousOptionException(UnrecognizedOptionException):
    @staticmethod
    def createMessage(option, matchingOptions):
        return "Ambiguous option: '" + option + "'  (could be: '" + "', '".join(matchingOptions) + "')"
    def __init__(self, option, matchingOptions):
        super().__init__(AmbiguousOptionException.createMessage(option, matchingOptions), option)
        self.matchingOptions = list(matchingOptions)
    def getMatchingOptions(self):
        return self.matchingOptions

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
    @staticmethod
    def createMessage(missingOptions):
        msg = "Missing required option" + ("" if len(missingOptions) == 1 else "s") + ": "
        msg += ", ".join(str(o) for o in missingOptions)
        return msg
    def __init__(self, missingOptions_or_message):
        if isinstance(missingOptions_or_message, list):
            super().__init__(MissingOptionException.createMessage(missingOptions_or_message))
            self.missingOptions = list(missingOptions_or_message)
        else:
            super().__init__(missingOptions_or_message)
            self.missingOptions = None
    def getMissingOptions(self):
        return self.missingOptions

class AlreadySelectedException(ParseException):
    def __init__(self, group_or_message, option=None):
        if isinstance(group_or_message, OptionGroup) and option is not None:
            super().__init__("The option '" + option.getKey() + "' was specified but an option from this group has already been selected: '" + str(group_or_message.getSelected()) + "'")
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
            self.option = OptionValidator.validate(option)
            self.longOption = None
            self.argCount = Option.UNINITIALIZED
            self.description = longOption_or_description
        else:
            self.option = OptionValidator.validate(option)
            self.longOption = longOption_or_description
            self.argCount = 1 if hasArg else Option.UNINITIALIZED
            self.description = description
        self.argName = None
        self.optionalArg = False
        self.required = False
        self.values = []
        self.valueSeparator = '\0'
        self.deprecated = None
    def getOpt(self):
        return self.option
    def getLongOpt(self):
        return self.longOption
    def setLongOpt(self, longOpt):
        self.longOption = longOpt
    def hasLongOpt(self):
        return self.longOption is not None
    def hasArg(self):
        return self.argCount > 0 or self.argCount == Option.UNLIMITED_VALUES
    def isRequired(self):
        return self.required
    def setRequired(self, required):
        self.required = required
    def getValue(self):
        return self.values[0] if self.values else None
    def getValues(self):
        return self.values if self.values else None
    def getValuesList(self):
        return self.values
    def getDescription(self):
        return self.description
    def setDescription(self, description):
        self.description = description
    def getArgName(self):
        return self.argName
    def setArgName(self, argName):
        self.argName = argName
    def hasOptionalArg(self):
        return self.optionalArg
    def setOptionalArg(self, optionalArg):
        self.optionalArg = optionalArg
    def getArgs(self):
        return self.argCount
    def setArgs(self, num):
        self.argCount = num
    def getKey(self):
        return self.option if self.option is not None else self.longOption
    def acceptsArg(self):
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self):
        if self.optionalArg:
            return False
        if self.argCount == Option.UNLIMITED_VALUES:
            return len(self.values) == 0
        return self.acceptsArg()
    def hasArgs(self):
        return self.argCount > 1 or self.argCount == Option.UNLIMITED_VALUES
    def hasValueSeparator(self):
        return ord(self.valueSeparator) > 0
    def getValueSeparator(self):
        return self.valueSeparator
    def setValueSeparator(self, sep):
        self.valueSeparator = sep
    def processValue(self, value):
        if self.argCount == Option.UNINITIALIZED:
            raise ValueError("NO_ARGS_ALLOWED")
        add = value
        if self.hasValueSeparator():
            sep = self.getValueSeparator()
            index = add.find(sep)
            while index != -1:
                if len(self.values) == self.argCount - 1:
                    break
                self._add(add[:index])
                add = add[index + 1:]
                index = add.find(sep)
        self._add(add)
    def _add(self, value):
        if not self.acceptsArg():
            raise ValueError("Cannot add value, list full.")
        self.values.append(value)
    def isDeprecated(self):
        return self.deprecated is not None
    def clone(self):
        other = copy.copy(self)
        other.values = list(self.values)
        return other
    def __eq__(self, other):
        if self is other:
            return True
        if not isinstance(other, Option):
            return False
        return self.option == other.option and self.longOption == other.longOption
    def __hash__(self):
        return hash((self.option, self.longOption))

class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, option):
        self.optionMap[option.getKey()] = option
        return self
    def getNames(self):
        return sorted(list(self.optionMap.keys()))
    def getOptions(self):
        return list(self.optionMap.values())
    def getSelected(self):
        return self.selected
    def setSelected(self, option):
        if option is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != option.getKey():
            raise AlreadySelectedException(self, option)
        self.selected = option.getKey()
    def isRequired(self):
        return self.required
    def setRequired(self, required):
        self.required = required
    def isSelected(self):
        return self.selected is not None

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
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def hasLongOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.longOpts
    def hasShortOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.shortOpts
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        if clean in self.shortOpts:
            return self.shortOpts[clean]
        return self.longOpts.get(clean)
    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())
    def getOptionGroups(self):
        return list(set(self.optionGroups.values()))
    def getRequiredOptions(self):
        return self.requiredOpts
    def getMatchingOptions(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        if clean in self.longOpts:
            return [clean]
        return [lo for lo in self.longOpts if lo.startswith(clean)]

class CommandLine:
    def __init__(self, args=None, options=None):
        self.args = args if args is not None else []
        self.options = options if options is not None else []
    def addArg(self, arg):
        if arg is not None:
            self.args.append(arg)
    def addOption(self, opt):
        if opt is not None:
            self.options.append(opt)
    def hasOption(self, opt):
        if isinstance(opt, str):
            return self._resolveOption(opt) is not None
        return opt in self.options
    def getOptionValue(self, opt):
        vals = self.getOptionValues(opt)
        return vals[0] if vals else None
    def getOptionValues(self, opt):
        res = self._resolveOption(opt) if isinstance(opt, str) else opt
        if res is None:
            return None
        values = []
        for o in self.options:
            if o == res:
                values.extend(o.getValuesList())
        return values if values else None
    def getArgs(self):
        return self.args
    def _resolveOption(self, opt):
        actual = Util.stripLeadingHyphens(opt)
        if actual:
            for o in self.options:
                if actual == o.getOpt() or actual == o.getLongOpt():
                    return o
        return None

class DefaultParser:
    def __init__(self, allowPartialMatching=True):
        self.allowPartialMatching = allowPartialMatching
        self.stripLeadingAndTrailingQuotes = None
    def parse(self, options, arguments, stopAtNonOption=False):
        self.options = options
        self.stopAtNonOption = stopAtNonOption
        self.skipParsing = False
        self.currentOption = None
        self.expectedOpts = list(options.getRequiredOptions())
        for group in options.getOptionGroups():
            group.setSelected(None)
        self.cmd = CommandLine()
        if arguments:
            for arg in arguments:
                self._handleToken(arg)
        self._checkRequiredArgs()
        self._checkRequiredOptions()
        return self.cmd
    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing:
            self.cmd.addArg(token)
        elif token == "--":
            self.skipParsing = True
        elif self.currentOption and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.processValue(self._stripLeadingAndTrailingQuotesDefaultOn(token))
        elif token.startswith("--"):
            self._handleLongOption(token)
        elif token.startswith("-") and token != "-":
            self._handleShortAndLongOption(token)
        else:
            self._handleUnknownToken(token)
        if self.currentOption and not self.currentOption.acceptsArg():
            self.currentOption = None
    def _isArgument(self, token):
        return not self._isOption(token) or self._isNegativeNumber(token)
    def _isNegativeNumber(self, token):
        try:
            float(token)
            return True
        except:
            return False
    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)
    def _isLongOption(self, token):
        if not token.startswith("-") or len(token) == 1:
            return False
        pos = token.find("=")
        t = token if pos == -1 else token[:pos]
        if self._getMatchingLongOptions(t):
            return True
        if self._getLongPrefix(token) and not token.startswith("--"):
            return True
        return False
    def _isShortOption(self, token):
        if not token.startswith("-") or len(token) == 1:
            return False
        pos = token.find("=")
        optName = token[1:] if pos == -1 else token[1:pos]
        if self.options.hasShortOption(optName):
            return True
        return len(optName) > 0 and self.options.hasShortOption(optName[0])
    def _handleLongOption(self, token):
        if "=" not in token:
            self._handleLongOptionWithoutEqual(token)
        else:
            self._handleLongOptionWithEqual(token)
    def _handleLongOptionWithoutEqual(self, token):
        matchingOpts = self._getMatchingLongOptions(token)
        if not matchingOpts:
            self._handleUnknownToken(self.currentToken)
        elif len(matchingOpts) > 1 and not self.options.hasLongOption(token):
            raise AmbiguousOptionException(token, matchingOpts)
        else:
            key = token if self.options.hasLongOption(token) else matchingOpts[0]
            self._handleOption(self.options.getOption(key))
    def _handleLongOptionWithEqual(self, token):
        pos = token.find("=")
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
                self.currentOption.processValue(self._stripLeadingAndTrailingQuotesDefaultOff(value))
                self.currentOption = None
            else:
                self._handleUnknownToken(self.currentToken)
    def _getMatchingLongOptions(self, token):
        if self.allowPartialMatching:
            return self.options.getMatchingOptions(token)
        res = []
        if self.options.hasLongOption(token):
            res.append(self.options.getOption(token).getLongOpt())
        return res
    def _handleShortAndLongOption(self, hyphenToken):
        token = Util.stripLeadingHyphens(hyphenToken)
        pos = token.find("=")
        if len(token) == 1:
            if self.options.hasShortOption(token):
                self._handleOption(self.options.getOption(token))
            else:
                self._handleUnknownToken(hyphenToken)
        elif pos == -1:
            if self.options.hasShortOption(token):
                self._handleOption(self.options.getOption(token))
            elif self._getMatchingLongOptions(token):
                self._handleLongOptionWithoutEqual(hyphenToken)
            else:
                opt = self._getLongPrefix(token)
                if opt and self.options.getOption(opt).acceptsArg():
                    self._handleOption(self.options.getOption(opt))
                    self.currentOption.processValue(self._stripLeadingAndTrailingQuotesDefaultOff(token[len(opt):]))
                    self.currentOption = None
                elif self._isJavaProperty(token):
                    self._handleOption(self.options.getOption(token[0]))
                    self.currentOption.processValue(self._stripLeadingAndTrailingQuotesDefaultOff(token[1:]))
                    self.currentOption = None
                else:
                    self._handleConcatenatedOptions(hyphenToken)
        else:
            opt = token[:pos]
            value = token[pos + 1:]
            if len(opt) == 1:
                option = self.options.getOption(opt)
                if option and option.acceptsArg():
                    self._handleOption(option)
                    self.currentOption.processValue(value)
                    self.currentOption = None
                else:
                    self._handleUnknownToken(hyphenToken)
            elif self._isJavaProperty(opt):
                self._handleOption(self.options.getOption(opt[0]))
                self.currentOption.processValue(opt[1:])
                self.currentOption.processValue(value)
                self.currentOption = None
            else:
                self._handleLongOptionWithEqual(hyphenToken)
    def _handleConcatenatedOptions(self, token):
        for i in range(1, len(token)):
            ch = token[i]
            if not self.options.hasOption(ch):
                self._handleUnknownToken(token[i:] if self.stopAtNonOption and i > 1 else token)
                break
            self._handleOption(self.options.getOption(ch))
            if self.currentOption and len(token) != i + 1:
                self.currentOption.processValue(self._stripLeadingAndTrailingQuotesDefaultOff(token[i + 1:]))
                break
    def _handleOption(self, option):
        self._checkRequiredArgs()
        copy_ = option.clone()
        self._updateRequiredOptions(copy_)
        self.cmd.addOption(copy_)
        self.currentOption = copy_ if copy_.hasArg() else None
    def _updateRequiredOptions(self, option):
        if option.isRequired():
            if option.getKey() in self.expectedOpts:
                self.expectedOpts.remove(option.getKey())
        group = self.options.getOptionGroup(option)
        if group:
            if group.isRequired():
                if group in self.expectedOpts:
                    self.expectedOpts.remove(group)
            group.setSelected(option)
    def _checkRequiredArgs(self):
        if self.currentOption and self.currentOption.requiresArg():
            if self._isJavaProperty(self.currentOption.getKey()) and len(self.currentOption.getValuesList()) == 1:
                return
            raise MissingArgumentException(self.currentOption)
    def _checkRequiredOptions(self):
        if self.expectedOpts:
            raise MissingOptionException(self.expectedOpts)
    def _handleUnknownToken(self, token):
        if token.startswith("-") and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException("Unrecognized option: " + token, token)
        self.cmd.addArg(token)
        if self.stopAtNonOption:
            self.skipParsing = True
    def _getLongPrefix(self, token):
        t = Util.stripLeadingHyphens(token)
        for i in range(len(t) - 2, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix):
                return prefix
        return None
    def _isJavaProperty(self, token):
        opt = token[0] if token else None
        option = self.options.getOption(opt)
        return option is not None and (option.getArgs() >= 2 or option.getArgs() == Option.UNLIMITED_VALUES)
    def _stripLeadingAndTrailingQuotesDefaultOff(self, token):
        if self.stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token
    def _stripLeadingAndTrailingQuotesDefaultOn(self, token):
        if self.stripLeadingAndTrailingQuotes is None or self.stripLeadingAndTrailingQuotes:
            return Util.stripLeadingAndTrailingQuotes(token)
        return token
