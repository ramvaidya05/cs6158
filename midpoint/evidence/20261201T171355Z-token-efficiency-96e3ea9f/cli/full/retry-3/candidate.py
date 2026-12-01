import collections
import copy
import re

class ParseException(Exception):
    pass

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

class AmbiguousOptionException(UnrecognizedOptionException):
    def __init__(self, option, matchingOptions):
        super().__init__(f"Ambiguous option: '{option}'  (could be: {', '.join([f"'{m}'" for m in matchingOptions])})", option)
        self.matchingOptions = matchingOptions
    def getMatchingOptions(self): return self.matchingOptions

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    EMPTY_ARRAY = []

    def __init__(self, opt, longOpt=None, hasArg=False, description=None):
        self.option = opt
        self.longOption = longOpt
        self.description = description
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
    def __eq__(self, other):
        if not isinstance(other, Option): return False
        return self.option == other.option and self.longOption == other.longOption
    def getValuesList(self): return self.values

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
    def getOptionGroups(self):
        return list(set(self.optionGroups.values()))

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
        clean = opt.lstrip('-')
        return any(o.getKey() == clean or o.getLongOpt() == clean for o in self.options)
    def getOptionValue(self, opt):
        clean = opt.lstrip('-')
        for o in self.options:
            if o.getKey() == clean or o.getLongOpt() == clean:
                return o.getValue()
        return None
    def getOptionValues(self, opt):
        clean = opt.lstrip('-')
        for o in self.options:
            if o.getKey() == clean or o.getLongOpt() == clean:
                return o.getValues()
        return None
    def getArgs(self):
        return self.args
    def addOption(self, opt): self.options.append(opt)
    def addArg(self, arg): self.args.append(arg)

class DefaultParser:
    def __init__(self, stopAtNonOption=False):
        self.stopAtNonOption = stopAtNonOption

    def parse(self, options, arguments, stopAtNonOption=False):
        cmd = CommandLine([], [])
        idx = 0
        while idx < len(arguments):
            token = arguments[idx]
            if token == "--":
                idx += 1
                while idx < len(arguments):
                    cmd.addArg(arguments[idx])
                    idx += 1
                break
            elif token.startswith("--"):
                if '=' in token:
                    key, val = token.split('=', 1)
                    opt = options.getOption(key.lstrip('-'))
                    if opt:
                        new_opt = opt.clone()
                        new_opt.processValue(val)
                        cmd.addOption(new_opt)
                    else:
                        raise UnrecognizedOptionException("Unrecognized option", token)
                else:
                    opt = options.getOption(token.lstrip('-'))
                    if opt:
                        new_opt = opt.clone()
                        cmd.addOption(new_opt)
                    else:
                        raise UnrecognizedOptionException("Unrecognized option", token)
            elif token.startswith("-") and len(token) > 1:
                key = token[1:]
                opt = options.getOption(key)
                if opt:
                    new_opt = opt.clone()
                    if new_opt.hasArg() and idx + 1 < len(arguments):
                         new_opt.processValue(arguments[idx+1])
                         idx += 1
                    cmd.addOption(new_opt)
                else:
                    if stopAtNonOption: cmd.addArg(token)
                    else: raise UnrecognizedOptionException("Unrecognized option", token)
            else:
                cmd.addArg(token)
            idx += 1
        return cmd