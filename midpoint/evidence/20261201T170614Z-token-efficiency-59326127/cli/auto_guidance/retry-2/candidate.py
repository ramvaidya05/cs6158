import copy

class ParseException(Exception): pass
class AlreadySelectedException(ParseException): 
    def __init__(self, group, option): 
        super().__init__("Already selected"); self.group = group; self.option = option
class AmbiguousOptionException(ParseException): 
    def __init__(self, option, matchingOptions): 
        super().__init__("Ambiguous"); self.matchingOptions = matchingOptions
class MissingArgumentException(ParseException): 
    def __init__(self, option): 
        super().__init__("Missing arg"); self.option = option
class MissingOptionException(ParseException): 
    def __init__(self, missingOptions): 
        super().__init__("Missing option"); self.missingOptions = missingOptions
class UnrecognizedOptionException(ParseException): 
    def __init__(self, message, option=None): 
        super().__init__(message); self.option = option

class Util:
    @staticmethod
    def stripLeadingHyphens(s):
        if not s: return s
        if s.startswith("--"): return s[2:]
        if s.startswith("-"): return s[1:]
        return s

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
    def clone(self):
        o = copy.copy(self); o.values = list(self.values); return o
    def getKey(self): return self.option if self.option is not None else self.longOption
    def getOpt(self): return self.option
    def getLongOpt(self): return self.longOption
    def hasArg(self): return self.argCount > 0
    def isRequired(self): return self.required
    def setRequired(self, r): self.required = r
    def getValue(self): return self.values[0] if self.values else None
    def getValues(self): return self.values if self.values else None
    def getValuesList(self): return self.values
    def processValue(self, v): self.values.append(v)
    def getDescription(self): return self.description
    def setDescription(self, d): self.description = d
    def getArgName(self): return self.argName
    def setArgName(self, n): self.argName = n
    def hasLongOpt(self): return self.longOption is not None
    def hasOptionalArg(self): return self.optionalArg
    def setOptionalArg(self, o): self.optionalArg = o
    def getArgs(self): return self.argCount
    def setArgs(self, a): self.argCount = a
    def __eq__(self, other): return isinstance(other, Option) and self.option == other.option and self.longOption == other.longOption
    def __hash__(self): return hash((self.option, self.longOption))

class OptionGroup:
    def __init__(self): self.options = {}; self.selected = None; self.required = False
    def addOption(self, o): self.options[o.getKey()] = o; return self
    def getNames(self): return list(self.options.keys())
    def getSelected(self): return self.selected
    def isRequired(self): return self.required
    def setRequired(self, r): self.required = r
    def setSelected(self, o): 
        if self.selected is not None and self.selected != o.getKey(): raise AlreadySelectedException(self, o)
        self.selected = o.getKey()

class Options:
    def __init__(self): self.short = {}; self.long = {}; self.required = []; self.groups = {}
    def addOption(self, o):
        key = o.getKey()
        if o.getLongOpt(): self.long[o.getLongOpt()] = o
        if o.isRequired(): self.required.append(key)
        self.short[key] = o; return self
    def addOptionGroup(self, g):
        if g.isRequired(): self.required.append(g)
        for o in g.options.values(): self.addOption(o); self.groups[o.getKey()] = g
        return self
    def hasOption(self, o): return Util.stripLeadingHyphens(o) in self.short or Util.stripLeadingHyphens(o) in self.long
    def getMatchingOptions(self, o):
        clean = Util.stripLeadingHyphens(o)
        if clean in self.long: return [clean]
        return [l for l in self.long if l.startswith(clean)]
    def getRequiredOptions(self): return self.required
    def getOption(self, o): return self.short.get(Util.stripLeadingHyphens(o)) or self.long.get(Util.stripLeadingHyphens(o))
    def getOptionGroups(self): return set(self.groups.values())

class CommandLine:
    def __init__(self, args, opts): self.args = args; self.opts = opts
    def hasOption(self, o): return any(opt.getKey() == o or opt.getLongOpt() == o for opt in self.opts)
    def getOptionValue(self, o): 
        for opt in self.opts: 
            if opt.getKey() == o or opt.getLongOpt() == o: return opt.getValue()
        return None
    def getOptionValues(self, o):
        for opt in self.opts: 
            if opt.getKey() == o or opt.getLongOpt() == o: return opt.getValues()
        return None
    def getArgs(self): return self.args

class DefaultParser:
    def __init__(self, stopAtNonOption=False): self.stopAtNonOption = stopAtNonOption
    def parse(self, options, args, stopAtNonOption=None):
        stop = self.stopAtNonOption if stopAtNonOption is None else stopAtNonOption
        cmd_opts = []; cmd_args = []; skip = False; idx = 0
        while idx < len(args):
            tok = args[idx]
            if skip: cmd_args.append(tok)
            elif tok == "--": skip = True
            elif tok.startswith("--"):
                if "=" in tok:
                    key, val = tok.split("=", 1)
                    opt = options.getOption(key)
                    if not opt: raise UnrecognizedOptionException("Unrecognized", key)
                    clone = opt.clone(); clone.processValue(val); cmd_opts.append(clone)
                else:
                    opt = options.getOption(tok)
                    if not opt: raise UnrecognizedOptionException("Unrecognized", tok)
                    clone = opt.clone()
                    if clone.hasArg() and idx + 1 < len(args): clone.processValue(args[idx + 1]); idx += 1
                    cmd_opts.append(clone)
            elif tok.startswith("-") and len(tok) > 1:
                opt = options.getOption(tok)
                if not opt: raise UnrecognizedOptionException("Unrecognized", tok)
                clone = opt.clone()
                if clone.hasArg() and idx + 1 < len(args): clone.processValue(args[idx + 1]); idx += 1
                cmd_opts.append(clone)
            elif stop: skip = True; cmd_args.append(tok)
            else: cmd_args.append(tok)
            idx += 1
        return CommandLine(cmd_args, cmd_opts)