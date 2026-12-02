import copy

class ParseException(Exception):
    def __init__(self, message=None):
        if isinstance(message, Exception):
            super().__init__(str(message))
        else:
            super().__init__(message)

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

class MissingArgumentException(ParseException):
    def __init__(self, option_or_message):
        if isinstance(option_or_message, Option):
            super().__init__('Missing argument for option: ' + option_or_message.getKey())
            self.option = option_or_message
        else:
            super().__init__(option_or_message)
            self.option = None
    def getOption(self):
        return self.option

class MissingOptionException(ParseException):
    def __init__(self, missing_options_or_message):
        if isinstance(missing_options_or_message, list):
            msg = self._createMessage(missing_options_or_message)
            super().__init__(msg)
            self.missingOptions = missing_options_or_message
        else:
            super().__init__(missing_options_or_message)
            self.missingOptions = None
    def _createMessage(self, missingOptions):
        buf = 'Missing required option' + ('' if len(missingOptions) == 1 else 's') + ': '
        buf += ', '.join(map(str, missingOptions))
        return buf
    def getMissingOptions(self):
        return self.missingOptions

class AlreadySelectedException(ParseException):
    def __init__(self, group_or_message, option=None):
        if isinstance(group_or_message, OptionGroup):
            msg = f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group_or_message.getSelected()}'"
            super().__init__(msg)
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

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        super().__init__(self._createMessage(option, matchingOptions), option)
        self.matchingOptions = matchingOptions
    def _createMessage(self, option, matchingOptions):
        return f"Ambiguous option: '{option}'  (could be: {', '.join(["'" + o + "'" for o in matchingOptions])})"
    def getMatchingOptions(self):
        return self.matchingOptions

class _Util:
    @staticmethod
    def isEmpty(s):
        return s is None or len(s) == 0
    @staticmethod
    def stripLeadingHyphens(str_val):
        if _Util.isEmpty(str_val):
            return str_val
        if str_val.startswith('--'):
            return str_val[2:]
        if str_val.startswith('-'):
            return str_val[1:]
        return str_val
    @staticmethod
    def stripLeadingAndTrailingQuotes(str_val):
        if _Util.isEmpty(str_val):
            return str_val
        length = len(str_val)
        if length > 1 and str_val.startswith('"') and str_val.endswith('"') and str_val[1:length-1].find('"') == -1:
            return str_val[1:length-1]
        return str_val

class _OptionValidator:
    ADDITIONAL_OPTION_CHARS = ['?', '@']
    ADDITIONAL_LONG_CHARS = ['-']
    @staticmethod
    def isValidOpt(c):
        return c.isalnum() or c == '_' or c == '$' or c in _OptionValidator.ADDITIONAL_OPTION_CHARS
    @staticmethod
    def isValidChar(c):
        return c.isalnum() or c == '_' or c == '$' or c in _OptionValidator.ADDITIONAL_LONG_CHARS
    @staticmethod
    def validate(option):
        if option is None:
            return None
        if not option:
            raise ValueError('Empty option name.')
        if not _OptionValidator.isValidOpt(option[0]):
            raise ValueError(f"Illegal option name '{option[0]}'.")
        if len(option) > 1:
            for i in range(1, len(option)):
                if not _OptionValidator.isValidChar(option[i]):
                    raise ValueError(f"The option '{option}' contains an illegal character : '{option[i]}'.")
        return option

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    def __init__(self, option, longOption_or_desc, hasArg=None, description=None):
        if hasArg is None:
            self.option = _OptionValidator.validate(option)
            self.longOption = None
            self.argCount = Option.UNINITIALIZED
            self.description = longOption_or_desc
        else:
            self.option = _OptionValidator.validate(option)
            self.longOption = longOption_or_desc
            self.argCount = 1 if hasArg else Option.UNINITIALIZED
            self.description = description
        self.required = False
        self.argName = None
        self.optionalArg = False
        self.values = []
        self.valueSeparator = '\0'
        self.type = str
    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def setLongOpt(self, longOpt): self.longOption = longOpt
    def hasLongOpt(self): return self.longOption is not None
    def hasArg(self): return self.argCount > 0 or self.argCount == Option.UNLIMITED_VALUES
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def isRequired(self): return self.required
    def setRequired(self, required): self.required = required
    def getArgName(self): return self.argName
    def setArgName(self, argName): self.argName = argName
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, optionalArg): self.optionalArg = optionalArg
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return self.values if self.values else None
    def getValuesList(self): return self.values
    def getDescription(self): return self.description
    def setDescription(self, description): self.description = description
    def getKey(self): return self.option if self.option is not None else self.longOption
    def acceptsArg(self): return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self): 
        if self.optionalArg: return False
        if self.argCount == Option.UNLIMITED_VALUES: return not self.values
        return self.acceptsArg()
    def hasArgs(self): return self.argCount > 1 or self.argCount == Option.UNLIMITED_VALUES
    def processValue(self, value):
        if self.argCount == Option.UNINITIALIZED: raise ValueError('NO_ARGS_ALLOWED')
        add = value
        if self.valueSeparator != '\0':
            sep = self.valueSeparator
            while sep in add:
                if len(self.values) == self.argCount - 1: break
                idx = add.find(sep)
                self._add(add[:idx])
                add = add[idx+1:]
        self._add(add)
    def _add(self, value):
        if not self.acceptsArg(): raise ValueError('Cannot add value, list full.')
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

class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, option):
        self.optionMap[option.getKey()] = option
        return self
    def getNames(self): return sorted(self.optionMap.keys())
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
        if opt.hasLongOpt(): self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key in self.requiredOpts: self.requiredOpts.remove(key)
            self.requiredOpts.append(key)
        self.shortOpts[key] = opt
        return self
    def addOptionGroup(self, group):
        if group.isRequired(): self.requiredOpts.append(group)
        for option in group.getOptions():
            option.setRequired(False)
            self.addOption(option)
            self.optionGroups[option.getKey()] = group
        return self
    def hasOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def hasLongOption(self, opt):
        return _Util.stripLeadingHyphens(opt) in self.longOpts
    def hasShortOption(self, opt):
        return _Util.stripLeadingHyphens(opt) in self.shortOpts
    def getOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean, self.longOpts.get(clean))
    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())
    def getOptionGroups(self): return list(set(self.optionGroups.values()))
    def getRequiredOptions(self): return list(self.requiredOpts)
    def getMatchingOptions(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        if clean in self.longOpts: return [clean]
        return [lo for lo in self.longOpts if lo.startswith(clean)]

class CommandLine:
    def __init__(self, args=None, options=None):
        self.args = args if args is not None else []
        self.options = options if options is not None else []
    def hasOption(self, opt):
        return self._resolveOption(opt) is not None
    def getOptionValue(self, opt):
        resolved = self._resolveOption(opt)
        if resolved is None: return None
        vals = self.getOptionValues(resolved.getKey())
        return vals[0] if vals else None
    def getOptionValues(self, opt):
        key = opt if isinstance(opt, str) else opt.getKey()
        clean = _Util.stripLeadingHyphens(key)
        vals = []
        for o in self.options:
            if o.getOpt() == clean or o.getLongOpt() == clean:
                vals.extend(o.getValuesList())
        return vals if vals else None
    def getArgs(self): return self.args
    def addArg(self, arg): self.args.append(arg)
    def addOption(self, opt): self.options.append(opt)
    def _resolveOption(self, opt):
        clean = _Util.stripLeadingHyphens(opt)
        for o in self.options:
            if o.getOpt() == clean or o.getLongOpt() == clean:
                return o
        return None

class DefaultParser:
    def __init__(self, allowPartialMatching=True):
        self.allowPartialMatching = allowPartialMatching
        self.stripLeadingAndTrailingQuotes = None
        self.cmd = None
        self.options = None
        self.stopAtNonOption = False
        self.currentToken = None
        self.currentOption = None
        self.skipParsing = False
        self.expectedOpts = []
    def parse(self, options, arguments, stopAtNonOption=False):
        self.options = options
        self.stopAtNonOption = stopAtNonOption
        self.skipParsing = False
        self.currentOption = None
        self.expectedOpts = list(options.getRequiredOptions())
        for group in options.getOptionGroups(): group.setSelected(None)
        self.cmd = CommandLine()
        if arguments:
            for arg in arguments: self._handleToken(arg)
        self._checkRequiredArgs()
        self._checkRequiredOptions()
        return self.cmd
    def _handleToken(self, token):
        self.currentToken = token
        if self.skipParsing:
            self.cmd.addArg(token)
        elif token == '--':
            self.skipParsing = True
        elif self.currentOption and self.currentOption.acceptsArg() and self._isArgument(token):
            self.currentOption.processValue(self._stripQuotesOn(token))
        elif token.startswith('--'):
            self._handleLongOption(token)
        elif token.startswith('-') and token != '-':
            self._handleShortAndLongOption(token)
        else:
            self._handleUnknownToken(token)
        if self.currentOption and not self.currentOption.acceptsArg():
            self.currentOption = None
    def _isArgument(self, token):
        return not self._isOption(token) or self._isNegativeNumber(token)
    def _isOption(self, token):
        return self._isLongOption(token) or self._isShortOption(token)
    def _isNegativeNumber(self, token):
        try:
            float(token)
            return True
        except ValueError: return False
    def _isLongOption(self, token):
        if not token.startswith('-') or len(token) == 1: return False
        pos = token.find('=')
        t = token if pos == -1 else token[:pos]
        if self._getMatchingLongOptions(t): return True
        if self._getLongPrefix(token) and not token.startswith('--'): return True
        return False
    def _isShortOption(self, token):
        if not token.startswith('-') or len(token) == 1: return False
        pos = token.find('=')
        name = token[1:pos] if pos != -1 else token[1:]
        if self.options.hasShortOption(name): return True
        return len(name) > 0 and self.options.hasShortOption(name[0])
    def _handleLongOption(self, token):
        if '=' not in token: self._handleLongOptionWithoutEqual(token)
        else: self._handleLongOptionWithEqual(token)
    def _handleLongOptionWithoutEqual(self, token):
        matches = self._getMatchingLongOptions(token)
        if not matches: self._handleUnknownToken(token)
        elif len(matches) > 1 and not self.options.hasLongOption(token): raise AmbiguousOptionException(token, matches)
        else:
            key = token if self.options.hasLongOption(token) else matches[0]
            self._handleOption(self.options.getOption(key))
    def _handleLongOptionWithEqual(self, token):
        pos = token.find('=')
        opt = token[:pos]
        val = token[pos+1:]
        matches = self._getMatchingLongOptions(opt)
        if not matches: self._handleUnknownToken(token)
        elif len(matches) > 1 and not self.options.hasLongOption(opt): raise AmbiguousOptionException(opt, matches)
        else:
            key = opt if self.options.hasLongOption(opt) else matches[0]
            option = self.options.getOption(key)
            if option.acceptsArg():
                self._handleOption(option)
                self.currentOption.processValue(self._stripQuotesOff(val))
                self.currentOption = None
            else: self._handleUnknownToken(token)
    def _handleShortAndLongOption(self, token):
        t = _Util.stripLeadingHyphens(token)
        pos = t.find('=')
        if len(t) == 1:
            if self.options.hasShortOption(t): self._handleOption(self.options.getOption(t))
            else: self._handleUnknownToken(token)
        elif pos == -1:
            if self.options.hasShortOption(t): self._handleOption(self.options.getOption(t))
            elif self._getMatchingLongOptions(token): self._handleLongOptionWithoutEqual(token)
            else:
                opt = self._getLongPrefix(t)
                if opt and self.options.getOption(opt).acceptsArg():
                    self._handleOption(self.options.getOption(opt))
                    self.currentOption.processValue(self._stripQuotesOff(t[len(opt):]))
                    self.currentOption = None
                elif self._isJavaProperty(t):
                    self._handleOption(self.options.getOption(t[0]))
                    self.currentOption.processValue(self._stripQuotesOff(t[1:]))
                    self.currentOption = None
                else: self._handleConcatenatedOptions(token)
        else:
            opt = t[:pos]
            val = t[pos+1:]
            if len(opt) == 1:
                o = self.options.getOption(opt)
                if o and o.acceptsArg():
                    self._handleOption(o)
                    self.currentOption.processValue(val)
                    self.currentOption = None
                else: self._handleUnknownToken(token)
            elif self._isJavaProperty(opt):
                self._handleOption(self.options.getOption(opt[0]))
                self.currentOption.processValue(opt[1:])
                self.currentOption.processValue(val)
                self.currentOption = None
            else: self._handleLongOptionWithEqual(token)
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
        self._updateRequiredOptions(copy_opt)
        self.cmd.addOption(copy_opt)
        self.currentOption = copy_opt if copy_opt.hasArg() else None
    def _checkRequiredArgs(self):
        if self.currentOption and self.currentOption.requiresArg():
            raise MissingArgumentException(self.currentOption)
    def _updateRequiredOptions(self, option):
        if option.isRequired():
            key = option.getKey()
            if key in self.expectedOpts: self.expectedOpts.remove(key)
        group = self.options.getOptionGroup(option)
        if group:
            if group.isRequired():
                if group in self.expectedOpts: self.expectedOpts.remove(group)
            group.setSelected(option)
    def _checkRequiredOptions(self):
        if self.expectedOpts: raise MissingOptionException(self.expectedOpts)
    def _handleUnknownToken(self, token):
        if token.startswith('-') and len(token) > 1 and not self.stopAtNonOption:
            raise UnrecognizedOptionException(f'Unrecognized option: {token}', token)
        self.cmd.addArg(token)
        if self.stopAtNonOption: self.skipParsing = True
    def _getMatchingLongOptions(self, token):
        t = _Util.stripLeadingHyphens(token)
        if self.allowPartialMatching: return self.options.getMatchingOptions(t)
        return [self.options.getOption(t).getLongOpt()] if self.options.hasLongOption(t) else []
    def _getLongPrefix(self, token):
        t = _Util.stripLeadingHyphens(token)
        for i in range(len(t)-1, 1, -1):
            prefix = t[:i]
            if self.options.hasLongOption(prefix): return prefix
        return None
    def _isJavaProperty(self, token):
        opt = token[0] if token else None
        o = self.options.getOption(opt)
        return o and (o.getArgs() >= 2 or o.getArgs() == Option.UNLIMITED_VALUES)
    def _stripQuotesOff(self, token):
        return _Util.stripLeadingAndTrailingQuotes(token) if self.stripLeadingAndTrailingQuotes else token
    def _stripQuotesOn(self, token):
        return _Util.stripLeadingAndTrailingQuotes(token) if self.stripLeadingAndTrailingQuotes is None or self.stripLeadingAndTrailingQuotes else token