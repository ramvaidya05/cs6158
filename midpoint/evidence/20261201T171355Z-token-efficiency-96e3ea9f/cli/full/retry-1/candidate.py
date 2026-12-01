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
    def __init__(self, opt, longOpt, hasArg, description):
        self.opt = opt
        self.longOpt = longOpt
        self.hasArg = hasArg
        self.description = description
        self.values = []
        self.required = False
        self.argName = None
        self.optionalArg = False
        self.argCount = 1 if hasArg else 0
    def getOpt(self): return self.opt
    def getLongOpt(self): return self.longOpt
    def hasArg(self): return self.hasArg
    def isRequired(self): return self.required
    def setRequired(self, req): self.required = req
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return list(self.values) if self.values else None
    def getDescription(self): return self.description
    def setDescription(self, desc): self.description = desc
    def getArgName(self): return self.argName
    def setArgName(self, name): self.argName = name
    def hasLongOpt(self): return self.longOpt is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, optArg): self.optionalArg = optArg
    def getArgs(self): return self.argCount
    def setArgs(self, num): self.argCount = num
    def getKey(self): return self.opt if self.opt else self.longOpt
    def clone(self):
        new_opt = copy.copy(self)
        new_opt.values = list(self.values)
        return new_opt
    def __eq__(self, other):
        return isinstance(other, Option) and self.getKey() == other.getKey()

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
        matches = [k for k in self.longOpts.keys() if k.startswith(clean)]
        return matches
    def addOptionGroup(self, group):
        for opt in group.getOptions():
            self.addOption(opt)
            self.optionGroups[opt.getKey()] = group
        return self
    def getOption(self, opt):
        clean = opt.lstrip('-')
        return self.shortOpts.get(clean) or self.longOpts.get(clean)

class CommandLine:
    def __init__(self, options_map, args):
        self.options_map = options_map
        self.remaining_args = args
    def hasOption(self, opt):
        return opt.lstrip('-') in self.options_map
    def getOptionValue(self, opt):
        o = self.options_map.get(opt.lstrip('-'))
        return o.getValue() if o else None
    def getOptionValues(self, opt):
        o = self.options_map.get(opt.lstrip('-'))
        return o.getValues() if o else None
    def getArgs(self):
        return self.remaining_args

class DefaultParser:
    def __init__(self, allowPartialMatching=True):
        self.allowPartialMatching = allowPartialMatching
    def parse(self, options, arguments, stopAtNonOption=False):
        processed_map = {}
        leftover_args = []
        args_iter = iter(arguments)
        
        for arg in args_iter:
            if arg.startswith('-'):
                if arg == "--":
                    leftover_args.extend(list(args_iter))
                    break
                
                opt = options.getOption(arg)
                if not opt:
                    if stopAtNonOption: leftover_args.append(arg)
                    else: raise UnrecognizedOptionException("Unrecognized option", arg)
                else:
                    opt_copy = opt.clone()
                    processed_map[opt_copy.getKey()] = opt_copy
                    if opt_copy.hasArg():
                        try:
                            val = next(args_iter)
                            opt_copy.values.append(val)
                        except StopIteration:
                            raise MissingArgumentException(opt_copy)
            else:
                leftover_args.append(arg)
        return CommandLine(processed_map, leftover_args)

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
    def getOptions(self):
        return self.optionMap.values()