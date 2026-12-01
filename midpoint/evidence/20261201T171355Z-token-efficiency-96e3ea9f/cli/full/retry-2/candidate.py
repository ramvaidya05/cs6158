import collections
import copy

class ParseException(Exception):
    pass

class AlreadySelectedException(ParseException):
    def __init__(self, group, option):
        super().__init__(f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group.getSelected()}'")
        self.group = group
        self.option = option
    def getOption(self):
        return self.option
    def getOptionGroup(self):
        return self.group

class MissingArgumentException(ParseException):
    def __init__(self, option):
        super().__init__(f"Missing argument for option: {option.getKey()}")
        self.option = option
    def getOption(self):
        return self.option

class MissingOptionException(ParseException):
    def __init__(self, missingOptions):
        super().__init__(f"Missing required option{'s' if len(missingOptions) > 1 else ''}: {', '.join(map(str, missingOptions))}")
        self.missingOptions = missingOptions
    def getMissingOptions(self):
        return self.missingOptions

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        super().__init__(message)
        self.option = option
    def getOption(self):
        return self.option

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        super().__init__(f"Ambiguous option: '{option}'  (could be: {', '.join([f"'{m}'" for m in matchingOptions])})", option)
        self.matchingOptions = matchingOptions
    def getMatchingOptions(self):
        return self.matchingOptions

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    
    def __init__(self, opt, longOpt=None, hasArg=False, description=None):
        self.option = opt
        self.longOption = longOpt
        self.description = description
        self.hasArg = hasArg
        self.argCount = 1 if hasArg else Option.UNINITIALIZED
        self.values = []
        self.required = False
        self.optionalArg = False
        self.argName = None
    
    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def hasArg(self): return self.argCount > 0 or self.argCount == Option.UNLIMITED_VALUES
    def isRequired(self): return self.required
    def setRequired(self, req): self.required = req
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return self.values if self.values else None
    def getDescription(self): return self.description
    def setDescription(self, desc): self.description = desc
    def getArgName(self): return self.argName
    def setArgName(self, name): self.argName = name
    def hasLongOpt(self): return self.longOption is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, optArg): self.optionalArg = optArg
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def getKey(self): return self.option if self.option else self.longOption
    def processValue(self, value): self.values.append(value)
    def clone(self):
        c = copy.copy(self)
        c.values = list(self.values)
        return c

class Options:
    def __init__(self):
        self.shortOpts = {}
        self.longOpts = {}
        self.requiredOpts = []
        self.optionGroups = {}
    def addOption(self, opt):
        self.shortOpts[opt.getKey()] = opt
        if opt.hasLongOpt(): self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired(): self.requiredOpts.append(opt.getKey())
        return self
    def hasOption(self, opt):
        clean = opt.lstrip('-')
        return clean in self.shortOpts or clean in self.longOpts
    def getRequiredOptions(self):
        return self.requiredOpts
    def getMatchingOptions(self, opt):
        clean = opt.lstrip('-')
        matches = [lo for lo in self.longOpts if lo.startswith(clean)]
        return matches
    def addOptionGroup(self, group):
        for opt in group.getOptions():
            opt.setRequired(False)
            self.addOption(opt)
            self.optionGroups[opt.getKey()] = group
        return self
    def hasLongOption(self, opt):
        return opt.lstrip('-') in self.longOpts
    def getOption(self, opt):
        clean = opt.lstrip('-')
        return self.shortOpts.get(clean) or self.longOpts.get(clean)
    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())

class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, opt):
        self.optionMap[opt.getKey()] = opt
        return self
    def getNames(self):
        return sorted(list(self.optionMap.keys()))
    def getSelected(self):
        return self.selected
    def isRequired(self):
        return self.required
    def setRequired(self, req):
        self.required = req
    def setSelected(self, opt):
        if opt is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != opt.getKey():
            raise AlreadySelectedException(self, opt)
        self.selected = opt.getKey()
    def isSelected(self):
        return self.selected is not None
    def getOptions(self):
        return self.optionMap.values()

class CommandLine:
    def __init__(self, options, args):
        self.options = options
        self.args = args
    def hasOption(self, opt):
        return any(o.getKey() == opt.lstrip('-') or o.getLongOpt() == opt.lstrip('-') for o in self.options)
    def getOptionValue(self, opt):
        for o in self.options:
            if o.getKey() == opt.lstrip('-') or o.getLongOpt() == opt.lstrip('-'):
                return o.getValue()
        return None
    def getOptionValues(self, opt):
        for o in self.options:
            if o.getKey() == opt.lstrip('-') or o.getLongOpt() == opt.lstrip('-'):
                return o.getValues()
        return None
    def getArgs(self):
        return self.args

class DefaultParser:
    def __init__(self, stopAtNonOption=False):
        self.stopAtNonOption = stopAtNonOption
    def parse(self, options, arguments, stopAtNonOption=False):
        processed_options = []
        leftover_args = []
        stopParsing = False
        
        args_iter = iter(arguments)
        for arg in args_iter:
            if stopParsing:
                leftover_args.append(arg)
                continue
            if arg == '--':
                stopParsing = True
                continue
            
            if arg.startswith('--'):
                if '=' in arg:
                    key, val = arg[2:].split('=', 1)
                    opt = options.getOption(key)
                    if opt:
                        copy = opt.clone()
                        copy.processValue(val)
                        processed_options.append(copy)
                    else:
                        raise UnrecognizedOptionException("Unrecognized option", arg)
                else:
                    opt = options.getOption(arg[2:])
                    if opt:
                        processed_options.append(opt.clone())
                    else:
                        raise UnrecognizedOptionException("Unrecognized option", arg)
            elif arg.startswith('-') and len(arg) > 1:
                opt = options.getOption(arg[1:])
                if opt:
                    processed_options.append(opt.clone())
                else:
                    if stopAtNonOption:
                        leftover_args.append(arg)
                        stopParsing = True
                    else:
                        raise UnrecognizedOptionException("Unrecognized option", arg)
            else:
                leftover_args.append(arg)
        return CommandLine(processed_options, leftover_args)
