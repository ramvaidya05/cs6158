import copy

class ParseException(Exception):
    @staticmethod
    def wrap(e):
        if isinstance(e, UnsupportedOperationException):
            raise e
        if isinstance(e, ParseException):
            return e
        return ParseException(e)

    def __init__(self, message_or_e=None):
        if isinstance(message_or_e, Exception):
            super().__init__(str(message_or_e))
        else:
            super().__init__(message_or_e)

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option

    def getOption(self):
        return self.option

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matching_options):
        msg = f"Ambiguous option: '{option}'  (could be: "
        msg += ", ".join((f"'{o}'" for o in matching_options))
        msg += ")"
        super().__init__(msg, option)
        self.matchingOptions = list(matching_options)

    def getMatchingOptions(self):
        return self.matchingOptions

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
            msg = "Missing required option" + ("" if len(missing_options_or_message) == 1 else "s") + ": "
            msg += ", ".join((str(o) for o in missing_options_or_message))
            super().__init__(msg)
            self.missingOptions = list(missing_options_or_message)
        else:
            super().__init__(missing_options_or_message)
            self.missingOptions = None

    def getMissingOptions(self):
        return self.missingOptions

class AlreadySelectedException(ParseException):
    def __init__(self, group_or_message, option=None):
        if isinstance(group_or_message, OptionGroup) and option is not None:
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

class _Char:
    APOS = "'"
    CR = "\r"
    EQUAL = "="
    LF = "\n"
    SP = " "
    TAB = "\t"

class _Util:
    EMPTY_STRING_ARRAY = []

    @staticmethod
    def isEmpty(s):
        return s is None or len(s) == 0

    @staticmethod
    def stripLeadingAndTrailingQuotes(s):
        if _Util.isEmpty(s):
            return s
        length = len(s)
        if length > 1 and s.startswith('"') and s.endswith('"') and s[1:-1].find('"') == -1:
            return s[1:-1]
        return s

    @staticmethod
    def stripLeadingHyphens(s):
        if _Util.isEmpty(s):
            return s
        if s.startswith("--"):
            return s[2:]
        if s.startswith("-"):
            return s[1:]
        return s

class _OptionValidator:
    @staticmethod
    def validate(option):
        if option is None:
            return None
        if not option:
            raise ValueError("Empty option name.")
        ch0 = option[0]
        if not (ch0.isalnum() or ch0 in ('_', '$', '?', '@')):
            raise ValueError(f"Illegal option name '{ch0}'.")
        for i in range(1, len(option)):
            ch = option[i]
            if not (ch.isalnum() or ch in ('_', '$', '-')):
                raise ValueError(f"The option '{option}' contains an illegal character : '{ch}'.")
        return option

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    EMPTY_ARRAY = []

    def __init__(self, option, longOption_or_description, hasArg=None, description=None):
        if hasArg is None:
            self.option = _OptionValidator.validate(option)
            self.longOption = None
            self.argCount = self.UNINITIALIZED
            self.description = longOption_or_description
        else:
            self.option = _OptionValidator.validate(option)
            self.longOption = longOption_or_description
            self.argCount = 1 if hasArg else self.UNINITIALIZED
            self.description = description
        self.argName = None
        self.optionalArg = False
        self.required = False
        self.values = []
        self.valueSeparator = "\0"
        self.type = str
        self.deprecated = None
        self.converter = None

    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def setLongOpt(self, lo): self.longOption = lo
    def hasArg(self): return self.argCount > 0 or self.argCount == self.UNLIMITED_VALUES
    def isRequired(self): return self.required
    def setRequired(self, r): self.required = r
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return list(self.values) if self.values else None
    def getValuesList(self): return self.values
    def getDescription(self): return self.description
    def setDescription(self, d): self.description = d
    def getArgName(self): return self.argName
    def setArgName(self, n): self.argName = n
    def hasLongOpt(self): return self.longOption is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, o): self.optionalArg = o
    def getArgs(self): return self.argCount
    def setArgs(self, n): self.argCount = n
    def getKey(self): return self.longOption if self.option is None else self.option
    def acceptsArg(self): return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self): return not self.optionalArg and (len(self.values) == 0 if self.argCount == self.UNLIMITED_VALUES else self.acceptsArg())
    def hasArgs(self): return self.argCount > 1 or self.argCount == self.UNLIMITED_VALUES
    def isDeprecated(self): return self.deprecated is not None
    def _add(self, v): 
        if not self.acceptsArg(): raise ValueError("Cannot add value, list full.")
        self.values.append(v)
    def processValue(self, v):
        if self.argCount == self.UNINITIALIZED: raise ValueError("NO_ARGS_ALLOWED")
        curr = v
        if self.valueSeparator != "\0":
            idx = curr.find(self.valueSeparator)
            while idx != -1:
                if len(self.values) == self.argCount - 1: break
                self._add(curr[:idx])
                curr = curr[idx+1:]
                idx = curr.find(self.valueSeparator)
        self._add(curr)
    def clone(self):
        cloned = copy.copy(self)
        cloned.values = list(self.values)
        return cloned
    def __eq__(self, other):
        if self is other: return True
        if not isinstance(other, Option): return False
        return self.option == other.option and self.longOption == other.longOption
    def __hash__(self):
        return hash((self.option, self.longOption))

class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, opt):
        self.optionMap[opt.getKey()] = opt
        return self
    def getNames(self): return sorted(list(self.optionMap.keys()))
    def getOptions(self): return list(self.optionMap.values())
    def getSelected(self): return self.selected
    def isRequired(self): return self.required
    def setRequired(self, r): self.required = r
    def isSelected(self): return self.selected is not None
    def setSelected(self, opt):
        if opt is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != opt.getKey():
            raise AlreadySelectedException(self, opt)
        self.selected = opt.getKey()

class Options:
    def __init__(self):
        self.shortOpts = {}
        self.longOpts = {}
        self.requiredOpts = []
        self.optionGroups = {}
    def addOption(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt(): self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key in self.requiredOpts: self.requiredOpts.remove(key)
            self.requiredOpts.append(key)
        self.shortOpts[key] = opt
        return self
    def hasOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def hasLongOption(self, opt): return _Util.stripLeadingHyphens(opt) in self.longOpts
    def hasShortOption(self, opt): return _Util.stripLeadingHyphens(opt) in self.shortOpts
    def getOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean) or self.longOpts.get(clean)
    def getOptionGroup(self, opt): return self.optionGroups.get(opt.getKey())
    def getOptionGroups(self): return list(set(self.optionGroups.values()))
    def getRequiredOptions(self): return list(self.requiredOpts)
    def getMatchingOptions(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        if clean in self.longOpts: return [clean]
        return [lo for lo in self.longOpts if lo.startswith(clean)]
    def addOptionGroup(self, group):
        if group.isRequired(): self.requiredOpts.append(group)
        for opt in group.getOptions():
            opt.setRequired(False)
            self.addOption(opt)
            self.optionGroups[opt.getKey()] = group
        return self

class CommandLine:
    def __init__(self, args=None, options=None):
        self.args = args if args is not None else []
        self.options = options if options is not None else []
    def hasOption(self, opt):
        if isinstance(opt, OptionGroup):
            return opt.isSelected() and self.hasOption(opt.getSelected())
        res = self._resolveOption(opt if isinstance(opt, str) else opt.getKey())
        return res is not None
    def getOptionValue(self, opt):
        vals = self.getOptionValues(opt)
        return vals[0] if vals else None
    def getOptionValues(self, opt):
        if isinstance(opt, OptionGroup):
            return self.getOptionValues(opt.getSelected()) if opt.isSelected() else None
        target = self._resolveOption(opt if isinstance(opt, str) else opt.getKey())
        if not target: return None
        values = []
        for o in self.options:
            if o == target: values.extend(o.getValuesList())
        return values if values else None
    def getArgs(self): return list(self.args)
    def addArg(self, a): 
        if a is not None: self.args.append(a)
    def addOption(self, o):
        if o is not None: self.options.append(o)
    def _resolveOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        for o in self.options:
            if clean == o.getOpt() or clean == o.getLongOpt(): return o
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
        for g in options.getOptionGroups(): g.setSelected(None)
        self.cmd = CommandLine()
        if arguments:
            for arg in arguments: self._handleToken(arg)
        self._checkRequiredArgs()
        self._checkRequiredOptions()
        return self.cmd
    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing: self.cmd.addArg(token)
        elif token == "--": self.skipParsing = True
        elif self.currentOption and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.processValue(self._stripQuotesOn(token))
        elif token.startswith("--"): self._handleLongOption(token)
        elif token.startswith("-") and token != "-": self._handleShortAndLongOption(token)
        else: self._handleUnknownToken(token)
        if self.currentOption and not self.currentOption.acceptsArg(): self.currentOption = None
    def _isArgument(self, token):
        return not self._isOption(token) or self._isNegativeNumber(token)
    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)
    def _isNegativeNumber(self, token):
        try: float(token); return True
        except: return False
    def _isLongOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        t = token[:pos] if pos != -1 else token
        if self._getMatchingLongOptions(t): return True
        return self._getLongPrefix(token) is not None and not token.startswith("--")
    def _isShortOption(self, token):
        if not token.startswith("-") or len(token) == 1: return False
        pos = token.find("=")
        name = token[1:pos] if pos != -1 else token[1:]
        return self.options.hasShortOption(name) or (len(name) > 0 and self.options.hasShortOption(name[0]))
    def _getMatchingLongOptions(self, token):
        if self.allowPartialMatching: return self.options.getMatchingOptions(token)
        clean = _Util.stripLeadingHyphens(token)
        return [self.options.getOption(clean).getLongOpt()] if self.options.hasLongOption(clean) else []
    def _getLongPrefix(self, token):
        t = _Util.stripLeadingHyphens(token)
        for i in range(len(t)-2, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix): return prefix
        return None
    def _handleUnknownToken(self, token):
        if token.startswith("-") and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException(f"Unrecognized option: {token}", token)
        self.cmd.addArg(token)
        if self.stopAtNonOption: self.skipParsing = True
    def _handleLongOption(self, token):
        pos = token.find("=")
        if pos == -1: self._handleLongOptionWithoutEqual(token)
        else: self._handleLongOptionWithEqual(token)
    def _handleLongOptionWithoutEqual(self, token):
        matches = self._getMatchingLongOptions(token)
        if not matches: self._handleUnknownToken(self.currentToken)
        elif len(matches) > 1 and not self.options.hasLongOption(_Util.stripLeadingHyphens(token)):
            raise AmbiguousOptionException(_Util.stripLeadingHyphens(token), matches)
        else:
            key = _Util.stripLeadingHyphens(token) if self.options.hasLongOption(_Util.stripLeadingHyphens(token)) else matches[0]
            self._handleOption(self.options.getOption(key))
    def _handleLongOptionWithEqual(self, token):
        pos = token.find("=")
        opt, val = token[:pos], token[pos+1:]
        matches = self._getMatchingLongOptions(opt)
        if not matches: self._handleUnknownToken(self.currentToken)
        elif len(matches) > 1 and not self.options.hasLongOption(_Util.stripLeadingHyphens(opt)):
            raise AmbiguousOptionException(_Util.stripLeadingHyphens(opt), matches)
        else:
            key = _Util.stripLeadingHyphens(opt) if self.options.hasLongOption(_Util.stripLeadingHyphens(opt)) else matches[0]
            option = self.options.getOption(key)
            if option.acceptsArg():
                self._handleOption(option)
                self.currentOption.processValue(self._stripQuotesOff(val))
                self.currentOption = None
            else: self._handleUnknownToken(self.currentToken)
    def _handleShortAndLongOption(self, hyphenToken):
        token = _Util.stripLeadingHyphens(hyphenToken)
        pos = token.find("=")
        if len(token) == 1:
            if self.options.hasShortOption(token): self._handleOption(self.options.getOption(token))
            else: self._handleUnknownToken(hyphenToken)
        elif pos == -1:
            if self.options.hasShortOption(token): self._handleOption(self.options.getOption(token))
            elif self._getMatchingLongOptions(hyphenToken): self._handleLongOptionWithoutEqual(hyphenToken)
            else:
                prefix = self._getLongPrefix(hyphenToken)
                if prefix and self.options.getOption(prefix).acceptsArg():
                    self._handleOption(self.options.getOption(prefix))
                    self.currentOption.processValue(self._stripQuotesOff(token[len(prefix):]))
                    self.currentOption = None
                elif self._isJavaProperty(token):
                    self._handleOption(self.options.getOption(token[0]))
                    self.currentOption.processValue(self._stripQuotesOff(token[1:]))
                    self.currentOption = None
                else: self._handleConcatenatedOptions(hyphenToken)
        else:
            opt, val = token[:pos], token[pos+1:]
            if len(opt) == 1:
                option = self.options.getOption(opt)
                if option and option.acceptsArg():
                    self._handleOption(option)
                    self.currentOption.processValue(val)
                    self.currentOption = None
                else: self._handleUnknownToken(hyphenToken)
            elif self._isJavaProperty(opt):
                self._handleOption(self.options.getOption(opt[0]))
                self.currentOption.processValue(opt[1:])
                self.currentOption.processValue(val)
                self.currentOption = None
            else: self._handleLongOptionWithEqual(hyphenToken)
    def _handleConcatenatedOptions(self, token):
        for i in range(1, len(token)):
            ch = token[i]
            if not self.options.hasOption(ch):
                self._handleUnknownToken(token[i:] if self.stopAtNonOption and i > 1 else token)
                break
            self._handleOption(self.options.getOption(ch))
            if self.currentOption and len(token) != i + 1:
                self.currentOption.processValue(self._stripQuotesOff(token[i+1:]))
                break
    def _handleOption(self, option):
        self._checkRequiredArgs()
        copy_opt = option.clone()
        if copy_opt.isRequired():
            if copy_opt.getKey() in self.expectedOpts: self.expectedOpts.remove(copy_opt.getKey())
        group = self.options.getOptionGroup(option)
        if group:
            if group.isRequired():
                if group in self.expectedOpts: self.expectedOpts.remove(group)
            group.setSelected(copy_opt)
        self.cmd.addOption(copy_opt)
        self.currentOption = copy_opt if copy_opt.hasArg() else None
    def _checkRequiredArgs(self):
        if self.currentOption and self.currentOption.requiresArg():
            raise MissingArgumentException(self.currentOption)
    def _checkRequiredOptions(self):
        if self.expectedOpts: raise MissingOptionException(self.expectedOpts)
    def _isJavaProperty(self, token):
        opt = token[0] if token else None
        option = self.options.getOption(opt)
        return option and (option.getArgs() >= 2 or option.getArgs() == Option.UNLIMITED_VALUES)
    def _stripQuotesOff(self, token):
        return _Util.stripLeadingAndTrailingQuotes(token) if self.stripLeadingAndTrailingQuotes else token
    def _stripQuotesOn(self, token):
        return _Util.stripLeadingAndTrailingQuotes(token) if self.stripLeadingAndTrailingQuotes is None or self.stripLeadingAndTrailingQuotes else token
