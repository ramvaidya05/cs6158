import copy
import sys

class ParseException(Exception): pass
class AlreadySelectedException(ParseException): 
    def __init__(self, group, option):
        super().__init__("Already selected")
        self.group = group
        self.option = option
class MissingArgumentException(ParseException): 
    def __init__(self, option):
        super().__init__(f"Missing argument for {option.getKey()}")
        self.option = option
class MissingOptionException(ParseException): 
    def __init__(self, missing): 
        super().__init__("Missing options")
        self.missing = missing
class UnrecognizedOptionException(ParseException): 
    def __init__(self, msg, opt=None): 
        super().__init__(msg)
        self.opt = opt

class Util:
    @staticmethod
    def stripLeadingHyphens(s):
        if not s: return s
        return s.lstrip('-')

class Option:
    def __init__(self, opt, longOpt=None, hasArg=False, desc=None):
        self.opt = opt
        self.longOpt = longOpt
        self.has_arg = hasArg
        self.description = desc
        self.values = []
        self.required = False
        self.argName = None
        self.optionalArg = False
        self.argCount = 1 if hasArg else -1
        self.valueSeparator = 0
    def clone(self):
        o = copy.copy(self)
        o.values = list(self.values)
        return o
    def getKey(self):
        return self.opt if self.opt else self.longOpt
    def getOpt(self): return self.opt
    def getLongOpt(self): return self.longOpt
    def hasArg(self): return self.argCount > 0 or self.argCount == -2
    def isRequired(self): return self.required
    def setRequired(self, r): self.required = r
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return self.values if self.values else None
    def getValuesList(self): return self.values
    def setDescription(self, d): self.description = d
    def getDescription(self): return self.description
    def getArgName(self): return self.argName
    def setArgName(self, n): self.argName = n
    def hasLongOpt(self): return self.longOpt is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, o): self.optionalArg = o
    def getArgs(self): return self.argCount
    def setArgs(self, n): self.argCount = n
    def processValue(self, v): self.values.append(v)
    def __eq__(self, o): return isinstance(o, Option) and (self.opt == o.opt and self.longOpt == o.longOpt)

class Options:
    def __init__(self):
        self.shortOpts = {}
        self.longOpts = {}
        self.required = []
    def addOption(self, opt):
        if opt.getOpt(): self.shortOpts[opt.getOpt()] = opt
        if opt.getLongOpt(): self.longOpts[opt.getLongOpt()] = opt
        if opt.isRequired(): self.required.append(opt.getKey())
        return self
    def getMatchingOptions(self, opt):
        res = []
        clean = Util.stripLeadingHyphens(opt)
        for lo in self.longOpts:
            if lo.startswith(clean): res.append(lo)
        return res
    def hasOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts
    def getOption(self, opt):
        clean = Util.stripLeadingHyphens(opt)
        return self.shortOpts.get(clean) or self.longOpts.get(clean)
    def getRequiredOptions(self):
        return self.required

class CommandLine:
    def __init__(self, opts, args):
        self.options = opts
        self.args = args
    def hasOption(self, opt):
        return any(o.getKey() == opt or o.getLongOpt() == opt for o in self.options)
    def getOptionValue(self, opt):
        for o in self.options:
            if o.getKey() == opt or o.getLongOpt() == opt: return o.getValue()
        return None
    def getOptionValues(self, opt):
        for o in self.options:
            if o.getKey() == opt or o.getLongOpt() == opt: return o.getValues()
        return None
    def getArgs(self): return self.args

class DefaultParser:
    def __init__(self, stop=False):
        self.stop = stop
    def parse(self, options, args, stopAtNonOption=None):
        stop = stopAtNonOption if stopAtNonOption is not None else self.stop
        parsed = []
        cmd_args = []
        skip = False
        i = 0
        while i < len(args):
            token = args[i]
            if skip:
                cmd_args.append(token)
            elif token == "--":
                skip = True
            elif token.startswith("--"):
                if '=' in token:
                    parts = token.split('=', 1)
                    opt = options.getOption(parts[0])
                    if not opt: raise UnrecognizedOptionException("Unknown", token)
                    clone = opt.clone()
                    clone.processValue(parts[1])
                    parsed.append(clone)
                else:
                    opt = options.getOption(token)
                    if not opt: raise UnrecognizedOptionException("Unknown", token)
                    clone = opt.clone()
                    if clone.hasArg() and i + 1 < len(args) and not args[i+1].startswith('-'):
                        clone.processValue(args[i+1])
                        i += 1
                    parsed.append(clone)
            elif token.startswith("-") and len(token) > 1:
                opt = options.getOption(token)
                if not opt: raise UnrecognizedOptionException("Unknown", token)
                clone = opt.clone()
                if clone.hasArg() and i + 1 < len(args) and not args[i+1].startswith('-'):
                    clone.processValue(args[i+1])
                    i += 1
                parsed.append(clone)
            else:
                if stop: skip = True
                cmd_args.append(token)
            i += 1
        return CommandLine(parsed, cmd_args)