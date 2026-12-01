import copy

class ParseException(Exception): pass

class AlreadySelectedException(ParseException):
    def __init__(self, group, option):
        super().__init__(f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group.getSelected()}'")
        self.group = group
        self.option = option
    def getOption(self): return self.option
    def getOptionGroup(self): return self.group

class MissingArgumentException(ParseException):
    def __init__(self, option):
        super().__init__(f"Missing argument for option: {option.getKey()}")
        self.option = option
    def getOption(self): return self.option

class MissingOptionException(ParseException):
    def __init__(self, missingOptions):
        super().__init__(f"Missing required option{'s' if len(missingOptions) > 1 else ''}: {', '.join(map(str, missingOptions))}")
        self.missingOptions = missingOptions
    def getMissingOptions(self): return self.missingOptions

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option
    def getOption(self): return self.option

class Util:
    @staticmethod
    def stripLeadingHyphens(str_val):
        if not str_val: return str_val
        return str_val.lstrip('-')

class Option:
    def __init__(self, option, longOption=None, hasArg=False, description=None):
        self.option = option
        self.longOption = longOption
        self.argCount = 1 if hasArg else 0
        self.description = description
        self.values = []
        self.required = False
        self.optionalArg = False
        self.argName = None
    def getKey(self):
        return self.option if self.option is not None else self.longOption
    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def hasArg(self): return self.argCount > 0 or self.argCount == -2
    def isRequired(self): return self.required
    def setRequired(self, required): self.required = required
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return self.values if self.values else None
    def getValuesList(self): return self.values
    def getDescription(self): return self.description
    def setDescription(self, desc): self.description = desc
    def getArgName(self): return self.argName
    def setArgName(self, name): self.argName = name
    def hasLongOpt(self): return self.longOption is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, opt): self.optionalArg = opt
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def processValue(self, value):
        if self.argCount == 0: raise IllegalArgumentException('NO_ARGS_ALLOWED')
        self.values.append(value)
    def clone(self):
        new_obj = copy.copy(self)
        new_obj.values = list(self.values)
        return new_obj
    def __eq__(self, other):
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
    def getNames(self):
        return sorted(list(self.optionMap.keys()))
    def getSelected(self):
        return self.selected
    def isRequired(self):
        return self.required
    def setRequired(self, required): self.required = required
    def setSelected(self, option):
        if option is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != option.getKey():
            raise AlreadySelectedException(self, option)
        self.selected = option.getKey()

class Options:
    def __init__(self):
        self.shortOpts = {}
        self.longOpts = {}
        self.requiredOpts = []
        self.optionGroups = {}
    def addOption(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt(): self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired(): self.requiredOpts.append(key)
        self.shortOpts[key] = opt
        return self
    def addOptionGroup(self, group):
        if group.isRequired(): self.requiredOpts.append(group)
        for opt in group.optionMap.values():
            opt.setRequired(False)
            self.addOption(opt)
            self.optionGroups[opt.getKey()] = group
        return self
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def getMatchingOptions(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        matches = []
        if clean in self.longOpts: return [clean]
        for lo in self.longOpts.keys():
            if lo.startswith(clean): matches.append(lo)
        return matches
    def getRequiredOptions(self):
        return self.requiredOpts
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean) or self.longOpts.get(clean)
    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())

class CommandLine:
    def __init__(self, args, options):
        self.args = args
        self.options = options
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return any(o.getOpt() == clean or o.getLongOpt() == clean for o in self.options)
    def getOptionValue(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        for o in self.options:
            if o.getOpt() == clean or o.getLongOpt() == clean:
                return o.getValue()
        return None
    def getOptionValues(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        for o in self.options:
            if o.getOpt() == clean or o.getLongOpt() == clean:
                return o.getValues()
        return None
    def getArgs(self):
        return self.args

class DefaultParser:
    def __init__(self, stopAtNonOption=False):
        self.stopAtNonOption = stopAtNonOption
    def parse(self, options, arguments, stopAtNonOption=None):
        stopAt = stopAtNonOption if stopAtNonOption is not None else self.stopAtNonOption
        cmd_options = []
        cmd_args = []
        skip = False
        expected = list(options.getRequiredOptions())
        it = iter(arguments)
        try:
            while True:
                token = next(it)
                if skip:
                    cmd_args.append(token)
                    continue
                if token == "--":
                    skip = True
                    continue
                if token.startswith("--"):
                    if '=' in token:
                        parts = token.split('=', 1)
                        opt = options.getOption(parts[0])
                        if not opt: raise UnrecognizedOptionException(f"Unrecognized: {token}", token)
                        copy_opt = opt.clone()
                        copy_opt.processValue(parts[1])
                        cmd_options.append(copy_opt)
                        if copy_opt.getKey() in expected: expected.remove(copy_opt.getKey())
                    else:
                        opt = options.getOption(token)
                        if not opt: raise UnrecognizedOptionException(f"Unrecognized: {token}", token)
                        copy_opt = opt.clone()
                        if copy_opt.hasArg():
                            try:
                                val = next(it)
                                copy_opt.processValue(val)
                            except StopIteration:
                                raise MissingArgumentException(copy_opt)
                        cmd_options.append(copy_opt)
                        if copy_opt.getKey() in expected: expected.remove(copy_opt.getKey())
                elif token.startswith("-") and len(token) > 1:
                    opt = options.getOption(token)
                    if not opt: raise UnrecognizedOptionException(f"Unrecognized: {token}", token)
                    copy_opt = opt.clone()
                    if copy_opt.hasArg():
                        try:
                            val = next(it)
                            copy_opt.processValue(val)
                        except StopIteration:
                            raise MissingArgumentException(copy_opt)
                    cmd_options.append(copy_opt)
                    if copy_opt.getKey() in expected: expected.remove(copy_opt.getKey())
                else:
                    if stopAt:
                        skip = True
                        cmd_args.append(token)
                    else:
                        cmd_args.append(token)
        except StopIteration: pass
        if expected: raise MissingOptionException(expected)
        return CommandLine(cmd_args, cmd_options)