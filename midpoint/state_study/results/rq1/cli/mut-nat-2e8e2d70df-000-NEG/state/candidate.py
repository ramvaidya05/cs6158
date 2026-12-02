import copy
import collections

class ParseException(Exception):
    def __init__(self, message_or_e):
        if isinstance(message_or_e, Exception):
            super().__init__(str(message_or_e))
        else:
            super().__init__(message_or_e)

    @staticmethod
    def wrap(e):
        if isinstance(e, (ParseException, UnsupportedOperationException)):
            return e
        return ParseException(e)

class UnsupportedOperationException(Exception):
    pass

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option
    def getOption(self):
        return self.option

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        super().__init__(AmbiguousOptionException.createMessage(option, matchingOptions), option)
        self.matchingOptions = list(matchingOptions)
    @staticmethod
    def createMessage(option, matchingOptions):
        return f"Ambiguous option: '{option}'  (could be: {', '.join(f"'{o}'" for o in matchingOptions)})"
    def getMatchingOptions(self):
        return self.matchingOptions

class AlreadySelectedException(ParseException):
    def __init__(self, group_or_message, option=None):
        if isinstance(group_or_message, OptionGroup):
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

class MissingArgumentException(ParseException):
    def __init__(self, option_or_message):
        if isinstance(option_or_message, Option):
            super().__init__(f"Missing argument for option: {option_or_message.getKey()}")
            self.option = option_or_message
        else:
            super().__init__(option_or_message)
            self.option = None
    def getOption(self):
        return self.option

class MissingOptionException(ParseException):
    def __init__(self, missing_options_or_message):
        if isinstance(missing_options_or_message, list):
            super().__init__(MissingOptionException.createMessage(missing_options_or_message))
            self.missingOptions = list(missing_options_or_message)
        else:
            super().__init__(missing_options_or_message)
            self.missingOptions = None
    @staticmethod
    def createMessage(missingOptions):
        suffix = "" if len(missingOptions) == 1 else "s"
        return f"Missing required option{suffix}: {', '.join(map(str, missingOptions))}"
    def getMissingOptions(self):
        return self.missingOptions

class Util:
    EMPTY_STRING_ARRAY = []
    @staticmethod
    def isEmpty(obj):
        return obj is None or len(obj) == 0
    @staticmethod
    def stripLeadingHyphens(s):
        if Util.isEmpty(s):
            return s
        if s.startswith("--"):
            return s[2:]
        if s.startswith("-"):
            return s[1:]
        return s
    @staticmethod
    def stripLeadingAndTrailingQuotes(s):
        if Util.isEmpty(s):
            return s
        length = len(s)
        if length > 1 and s.startswith('"') and s.endswith('"') and s[1:-1].find('"') == -1:
            return s[1:-1]
        return s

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
        if not OptionValidator.isValidOpt(option[0]):
            raise ValueError(f"Illegal option name '{option[0]}'.")
        if len(option) > 1:
            for char in option[1:]:
                if not OptionValidator.isValidChar(char):
                    raise ValueError(f"The option '{option}' contains an illegal character : '{char}'.")
        return option

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    def __init__(self, option, longOption=None, hasArg=False, description=None):
        self.option = OptionValidator.validate(option)
        self.longOption = longOption
        self.argCount = 1 if hasArg else Option.UNINITIALIZED
        self.description = description
        self.required = False
        self.optionalArg = False
        self.argName = None
        self.values = []
        self.valueSeparator = '\0'
        self.type = str
        self.deprecated = None

    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def setLongOpt(self, longOpt): self.longOption = longOpt
    def hasLongOpt(self): return self.longOption is not None
    def hasArg(self): return self.argCount > 0 or self.argCount == Option.UNLIMITED_VALUES
    def hasArgs(self): return self.argCount > 1 or self.argCount == Option.UNLIMITED_VALUES
    def isRequired(self): return self.required
    def setRequired(self, required): self.required = required
    def getDescription(self): return self.description
    def setDescription(self, description): self.description = description
    def getArgName(self): return self.argName
    def setArgName(self, argName): self.argName = argName
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, optionalArg): self.optionalArg = optionalArg
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def getKey(self): return self.option if self.option is not None else self.longOption
    def getValue(self, index=0):
        if index < 0 or index >= len(self.values):
            return None
        return self.values[index]
    def getValues(self):
        return self.values if self.values else None
    def getValuesList(self):
        return self.values
    def isDeprecated(self):
        return self.deprecated is not None
    def acceptsArg(self):
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self):
        if self.optionalArg:
            return False
        if self.argCount == Option.UNLIMITED_VALUES:
            return not self.values
        return self.acceptsArg()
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
    def _add(self, value):
        if not self.acceptsArg():
            raise ValueError("Cannot add value, list full.")
        self.values.append(value)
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
    def __str__(self):
        return f"[ Option {self.option} {self.longOption} :: {self.description} ]"

class OptionGroup:
    def __init__(self):
        self.optionMap = collections.OrderedDict()
        self.selected = None
        self.required = False
    def addOption(self, option):
        self.optionMap[option.getKey()] = option
        return self
    def getNames(self):
        return sorted(self.optionMap.keys())
    def getOptions(self):
        return list(self.optionMap.values())
    def getSelected(self):
        return self.selected
    def isSelected(self):
        return self.selected is not None
    def isRequired(self):
        return self.required
    def setRequired(self, required):
        self.required = required
    def setSelected(self, option):
        if option is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != option.getKey():
            raise AlreadySelectedException(self, option)
        self.selected = option.getKey()

class Options:
    def __init__(self):
        self.shortOpts = collections.OrderedDict()
        self.longOpts = collections.OrderedDict()
        self.requiredOpts = []
        self.optionGroups = collections.OrderedDict()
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
    def getOptions(self):
        return list(self.shortOpts.values())
    def getRequiredOptions(self):
        return self.requiredOpts
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean, self.longOpts.get(clean))
    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())
    def getOptionGroups(self):
        return list(set(self.optionGroups.values()))
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def hasLongOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.longOpts
    def hasShortOption(self, opt):
        return Util.stripLeadingHyphens(opt) in self.shortOpts
    def getMatchingOptions(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        if clean in self.longOpts: return [clean]
        return [lo for lo in self.longOpts if lo.startswith(clean)]

class CommandLine:
    def __init__(self, args=None, options=None):
        self.args = args if args is not None else []
        self.options = options if options is not None else []
    def addArg(self, arg):
        if arg is not None: self.args.append(arg)
    def addOption(self, opt):
        if opt is not None: self.options.append(opt)
    def getArgs(self): return self.args
    def _resolveOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        for o in self.options:
            if clean == o.getOpt() or clean == o.getLongOpt():
                return o
        return None
    def hasOption(self, opt):
        if isinstance(opt, Option): return opt in self.options
        return self._resolveOption(opt) is not None
    def getOptionValue(self, opt):
        o = opt if isinstance(opt, Option) else self._resolveOption(opt)
        if o is None: return None
        values = []
        for po in self.options:
            if po == o: values.extend(po.getValuesList())
        return values[0] if values else None
    def getOptionValues(self, opt):
        o = opt if isinstance(opt, Option) else self._resolveOption(opt)
        if o is None: return None
        values = []
        for po in self.options:
            if po == o: values.extend(po.getValuesList())
        return values if values else None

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
        for g in options.getOptionGroups(): g.setSelected(None)
        self.cmd = CommandLine()
        if arguments:
            for arg in arguments:
                self._handleToken(arg)
        self._checkRequiredArgs()
        self._checkRequiredOptions()
        return self.cmd
    def _checkRequiredArgs(self):
        if self.currentOption and self.currentOption.requiresArg():
            raise MissingArgumentException(self.currentOption)
    def _checkRequiredOptions(self):
        if self.expectedOpts:
            raise MissingOptionException(self.expectedOpts)
    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing:
            self.cmd.addArg(token)
        elif token == "--":
            self.skipParsing = True
        elif self.currentOption and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.processValue(Util.stripLeadingAndTrailingQuotes(token) if (self.stripLeadingAndTrailingQuotes is None or self.stripLeadingAndTrailingQuotes) else token)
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
        except: return False
    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)
    def _isLongOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        t = token if pos == -1 else token[:pos]
        if self._getMatchingLongOptions(t): return True
        if self._getLongPrefix(token) and not token.startswith("--"): return True
        return False
    def _isShortOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        name = token[1:] if pos == -1 else token[1:pos]
        return self.options.hasShortOption(name) or (len(name) > 0 and self.options.hasShortOption(name[0]))
    def _getMatchingLongOptions(self, token):
        if self.allowPartialMatching: return self.options.getMatchingOptions(token)
        res = []
        if self.options.hasLongOption(token): res.append(self.options.getOption(token).getLongOpt())
        return res
    def _getLongPrefix(self, token):
        t = Util.stripLeadingHyphens(token)
        for i in range(len(t)-2, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix): return prefix
        return None
    def _handleLongOption(self, token):
        pos = token.find("=")
        if pos == -1:
            self._handleLongOptionWithoutEqual(token)
        else:
            self._handleLongOptionWithEqual(token)
    def _handleLongOptionWithoutEqual(self, token):
        matches = self._getMatchingLongOptions(token)
        if not matches: self._handleUnknownToken(token)
        elif len(matches) > 1 and not self.options.hasLongOption(token): raise AmbiguousOptionException(token, matches)
        else:
            key = token if self.options.hasLongOption(token) else matches[0]
            self._handleOption(self.options.getOption(key))
    def _handleLongOptionWithEqual(self, token):
        pos = token.find("=")
        opt, val = token[:pos], token[pos+1:]
        matches = self._getMatchingLongOptions(opt)
        if not matches: self._handleUnknownToken(token)
        elif len(matches) > 1 and not self.options.hasLongOption(opt): raise AmbiguousOptionException(opt, matches)
        else:
            key = opt if self.options.hasLongOption(opt) else matches[0]
            o = self.options.getOption(key)
            if o.acceptsArg():
                self._handleOption(o)
                self.currentOption.processValue(Util.stripLeadingAndTrailingQuotes(val) if self.stripLeadingAndTrailingQuotes else val)
                self.currentOption = None
            else: self._handleUnknownToken(token)
    def _handleShortAndLongOption(self, token):
        t = Util.stripLeadingHyphens(token)
        pos = t.find("=")
        if len(t) == 1:
            if self.options.hasShortOption(t): self._handleOption(self.options.getOption(t))
            else: self._handleUnknownToken(token)
        elif pos == -1:
            if self.options.hasShortOption(t): self._handleOption(self.options.getOption(t))
            elif self._getMatchingLongOptions(t): self._handleLongOptionWithoutEqual(token)
            else:
                prefix = self._getLongPrefix(t)
                if prefix and self.options.getOption(prefix).acceptsArg():
                    o = self.options.getOption(prefix)
                    self._handleOption(o)
                    self.currentOption.processValue(Util.stripLeadingAndTrailingQuotes(t[len(prefix):]) if self.stripLeadingAndTrailingQuotes else t[len(prefix):])
                    self.currentOption = None
                else: self._handleConcatenatedOptions(token)
        else:
            opt, val = t[:pos], t[pos+1:]
            if len(opt) == 1:
                o = self.options.getOption(opt)
                if o and o.acceptsArg():
                    self._handleOption(o)
                    self.currentOption.processValue(val)
                    self.currentOption = None
                else: self._handleUnknownToken(token)
            else: self._handleLongOptionWithEqual(token)
    def _handleConcatenatedOptions(self, token):
        for i in range(1, len(token)):
            ch = token[i]
            if not self.options.hasOption(ch):
                self._handleUnknownToken(token[i:] if self.stopAtNonOption and i > 1 else token)
                break
            o = self.options.getOption(ch)
            self._handleOption(o)
            if self.currentOption and len(token) != i + 1:
                self.currentOption.processValue(Util.stripLeadingAndTrailingQuotes(token[i+1:]) if self.stripLeadingAndTrailingQuotes else token[i+1:])
                break
    def _handleOption(self, option):
        self._checkRequiredArgs()
        copy_opt = option.clone()
        self._updateRequiredOptions(copy_opt)
        self.cmd.addOption(copy_opt)
        self.currentOption = copy_opt if copy_opt.hasArg() else None
    def _updateRequiredOptions(self, option):
        if option.isRequired() and option.getKey() in self.expectedOpts:
            self.expectedOpts.remove(option.getKey())
        group = self.options.getOptionGroup(option)
        if group:
            if group.isRequired() and group in self.expectedOpts:
                self.expectedOpts.remove(group)
            group.setSelected(option)
    def _handleUnknownToken(self, token):
        if token.startswith("-") and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException(f"Unrecognized option: {token}", token)
        self.cmd.addArg(token)
        if self.stopAtNonOption: self.skipParsing = True