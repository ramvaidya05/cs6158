import copy
import collections
from typing import List, Optional, Any, Union
class ParseException(Exception):
    @staticmethod
    def wrap(e: Exception):
        if isinstance(e, ParseException):
            return e
        return ParseException(str(e))
class AlreadySelectedException(ParseException):
    def __init__(self, group, option):
        super().__init__(f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group.getSelected()}'")
        self.group = group
        self.option = option
    def getOption(self): return self.option
    def getOptionGroup(self): return self.group
class AmbiguousOptionException(ParseException):
    def __init__(self, option, matchingOptions):
        super().__init__(f"Ambiguous option: '{option}' (could be: {', '.join(matchingOptions)})")
        self.matchingOptions = matchingOptions
    def getMatchingOptions(self): return self.matchingOptions
class MissingArgumentException(ParseException):
    def __init__(self, option):
        super().__init__(f"Missing argument for option: {option.getKey()}")
        self.option = option
    def getOption(self): return self.option
class MissingOptionException(ParseException):
    def __init__(self, missingOptions):
        msg = f"Missing required option{'s' if len(missingOptions) > 1 else ''}: {', '.join(map(str, missingOptions))}"
        super().__init__(msg)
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
        if str_val.startswith("--"): return str_val[2:]
        if str_val.startswith("-"): return str_val[1:]
        return str_val
class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    def __init__(self, option, longOption=None, hasArg=False, description=None):
        self.option = option
        self.longOption = longOption
        self.argCount = 1 if hasArg else Option.UNINITIALIZED
        self.description = description
        self.values = []
        self.required = False
        self.optionalArg = False
        self.argName = None
        self.valueSeparator = 0
    def clone(self):
        new_opt = copy.copy(self)
        new_opt.values = list(self.values)
        return new_opt
    def getKey(self):
        return self.option if self.option else self.longOption
    def getOpt(self):
        return self.option
    def getLongOpt(self):
        return self.longOption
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
    def getDescription(self):
        return self.description
    def setDescription(self, description):
        self.description = description
    def getArgName(self):
        return self.argName
    def setArgName(self, argName):
        self.argName = argName
    def hasLongOpt(self):
        return self.longOption is not None
    def hasOptionalArg(self):
        return self.optionalArg
    def setOptionalArg(self, optionalArg):
        self.optionalArg = optionalArg
    def getArgs(self):
        return self.argCount
    def setArgs(self, num):
        self.argCount = num
    def processValue(self, value):
        if self.argCount == Option.UNINITIALIZED: raise ValueError("NO_ARGS_ALLOWED")
        self.values.append(value)
    def acceptsArg(self):
        return (self.hasArg() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)
    def requiresArg(self):
        if self.optionalArg: return False
        if self.argCount == Option.UNLIMITED_VALUES: return len(self.values) == 0
        return self.acceptsArg()
class OptionGroup:
    def __init__(self):
        self.optionMap = {}
        self.selected = None
        self.required = False
    def addOption(self, option):
        self.optionMap[option.getKey()] = option
        return self
    def getNames(self):
        return list(self.optionMap.keys())
    def getSelected(self):
        return self.selected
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
        self.shortOpts = {}
        self.longOpts = {}
        self.requiredOpts = []
        self.optionGroups = {}
    def addOption(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt():
            self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key not in self.requiredOpts: self.requiredOpts.append(key)
        self.shortOpts[key] = opt
        return self
    def addOptionGroup(self, group):
        for opt in group.optionMap.values():
            self.addOption(opt)
            self.optionGroups[opt.getKey()] = group
        return self
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def getRequiredOptions(self):
        return self.requiredOpts
    def getMatchingOptions(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        matching = []
        if clean in self.longOpts: return [clean]
        for longOpt in self.longOpts:
            if longOpt.startswith(clean): matching.append(longOpt)
        return matching
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean) or self.longOpts.get(clean)
class CommandLine:
    class Builder:
        def __init__(self):
            self.args = []
            self.options = []
        def addArg(self, arg):
            if arg: self.args.append(arg)
            return self
        def addOption(self, opt):
            if opt: self.options.append(opt)
            return self
        def build(self):
            return CommandLine(self.args, self.options)
    def __init__(self, args, options):
        self.args = args
        self.options = options
    @staticmethod
    def builder(): return CommandLine.Builder()
    def hasOption(self, opt):
        return any(o.getKey() == opt for o in self.options)
    def getOptionValue(self, opt):
        for o in self.options:
            if o.getKey() == opt:
                vals = o.getValues()
                return vals[0] if vals else None
        return None
    def getOptionValues(self, opt):
        for o in self.options:
            if o.getKey() == opt:
                return o.getValues()
        return None
    def getArgs(self):
        return self.args
class DefaultParser:
    def __init__(self, allowPartialMatching=True):
        self.allowPartialMatching = allowPartialMatching
        self.cmd = None
        self.options = None
    def parse(self, options, arguments, stopAtNonOption=False):
        self.options = options
        self.cmd = CommandLine.Builder().build()
        expected = list(options.getRequiredOptions())
        if arguments:
            for arg in arguments:
                opt = options.getOption(arg)
                if opt:
                    copy_opt = opt.clone()
                    self.cmd.options.append(copy_opt)
                    if copy_opt.getKey() in expected: expected.remove(copy_opt.getKey())
                else:
                    self.cmd.args.append(arg)
        if expected: raise MissingOptionException(expected)
        return self.cmd