import collections
import copy

class ParseException(Exception):
    pass

class AlreadySelectedException(ParseException):
    def __init__(self, group, option):
        self.group = group
        self.option = option
        super().__init__(f"The option '{option.getKey()}' was specified but an option from this group has already been selected: '{group.getSelected()}'")

class AmbiguousOptionException(ParseException):
    def __init__(self, option, matchingOptions):
        self.matchingOptions = list(matchingOptions)
        super().__init__(f"Ambiguous option: '{option}' (could be: {', '.join([f'\'{o}\'' for o in self.matchingOptions])})")

class MissingArgumentException(ParseException):
    def __init__(self, option):
        self.option = option
        super().__init__(f"Missing argument for option: {option.getKey()}")

class MissingOptionException(ParseException):
    def __init__(self, missingOptions):
        self.missingOptions = list(missingOptions)
        names = ", ".join(str(o) for o in self.missingOptions)
        super().__init__(f"Missing required option{'s' if len(self.missingOptions) > 1 else ''}: {names}")

class UnrecognizedOptionException(ParseException):
    def __init__(self, message, option=None):
        self.option = option
        super().__init__(message)

class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2
    EMPTY_ARRAY = []

    def __init__(self, option, longOption=None, hasArg=False, description=None):
        self.option = option
        self.longOption = longOption
        self.description = description
        self.argCount = 1 if hasArg else Option.UNINITIALIZED
        self.argName = None
        self.optionalArg = False
        self.required = False
        self.values = []
        self.valueSeparator = '\0'

    def clone(self):
        new_opt = Option(self.option, self.longOption, False, self.description)
        new_opt.argCount = self.argCount
        new_opt.argName = self.argName
        new_opt.optionalArg = self.optionalArg
        new_opt.required = self.required
        new_opt.values = list(self.values)
        new_opt.valueSeparator = self.valueSeparator
        return new_opt

    def getKey(self):
        return self.option if self.option is not None else self.longOption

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

    def getValuesList(self):
        return self.values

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

    def acceptsArg(self):
        return (self.hasArg() or self.hasOptionalArg()) and (self.argCount <= 0 or len(self.values) < self.argCount)

    def processValue(self, value):
        if self.argCount == Option.UNINITIALIZED:
            raise ValueError("NO_ARGS_ALLOWED")
        if self.valueSeparator != '\0' and self.valueSeparator in value:
            parts = value.split(self.valueSeparator)
            for p in parts:
                if self.argCount != Option.UNLIMITED_VALUES and len(self.values) >= self.argCount:
                    break
                self.values.append(p)
        else:
            self.values.append(value)

    def requiresArg(self):
        if self.optionalArg: return False
        if self.argCount == Option.UNLIMITED_VALUES: return len(self.values) == 0
        return self.acceptsArg()

class OptionGroup:
    def __init__(self):
        self.optionMap = collections.OrderedDict()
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

    def setRequired(self, required):
        self.required = required

    def setSelected(self, option):
        if option is None:
            self.selected = None
            return
        if self.selected is not None and self.selected != option.getKey():
            raise AlreadySelectedException(self, option)
        self.selected = option.getKey()

    def isSelected(self):
        return self.selected is not None

    def getOptions(self):
        return self.optionMap.values()

class Options:
    def __init__(self):
        self.shortOpts = collections.OrderedDict()
        self.longOpts = collections.OrderedDict()
        self.requiredOpts = []
        self.optionGroups = {}

    def addOption(self, opt):
        key = opt.getKey()
        if opt.getLongOpt():
            self.longOpts[opt.getLongOpt()] = opt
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
        clean = self._stripLeadingHyphens(opt)
        return clean in self.shortOpts or clean in self.longOpts

    def getOption(self, opt):
        clean = self._stripLeadingHyphens(opt)
        return self.shortOpts.get(clean) or self.longOpts.get(clean)

    def getRequiredOptions(self):
        return self.requiredOpts

    def getMatchingOptions(self, opt):
        clean = self._stripLeadingHyphens(opt)
        matching = []
        if clean in self.longOpts: return [clean]
        for longOpt in self.longOpts.keys():
            if longOpt.startswith(clean):
                matching.append(longOpt)
        return matching

    def getOptionGroup(self, opt):
        return self.optionGroups.get(opt.getKey())

    def getOptionGroups(self):
        return list(set(self.optionGroups.values()))

    def _stripLeadingHyphens(self, str_val):
        if not str_val: return str_val
        if str_val.startswith("--"): return str_val[2:]
        if str_val.startswith("-"): return str_val[1:]
        return str_val

class CommandLine:
    def __init__(self, args, options):
        self.args = args
        self.options = options

    def hasOption(self, opt):
        for option in self.options:
            if option.getKey() == opt or option.getLongOpt() == opt: return True
        return False

    def getOptionValue(self, opt):
        for option in self.options:
            if option.getKey() == opt or option.getLongOpt() == opt:
                return option.getValue()
        return None

    def getOptionValues(self, opt):
        for option in self.options:
            if option.getKey() == opt or option.getLongOpt() == opt:
                return option.getValues()
        return None

    def getArgs(self):
        return self.args

class DefaultParser:
    def __init__(self, stopAtNonOption=False):
        self.stopAtNonOption = stopAtNonOption

    def parse(self, options, arguments, stopAtNonOption=False):
        cmd_args = []
        cmd_options = []
        expected_opts = list(options.getRequiredOptions())
        i = 0
        skip_parsing = False
        current_option = None

        while i < len(arguments):
            arg = arguments[i]
            if skip_parsing:
                cmd_args.append(arg)
            elif arg == "--":
                skip_parsing = True
            elif current_option and current_option.acceptsArg() and not (arg.startswith("-") and len(arg) > 1):
                current_option.processValue(arg)
                if not current_option.acceptsArg(): current_option = None
            elif arg.startswith("-") and arg != "-":
                if "=" in arg and arg.startswith("--"):
                    parts = arg.split("=", 1)
                    key = parts[0]
                    val = parts[1]
                    if options.hasOption(key):
                        opt = options.getOption(key).clone()
                        cmd_options.append(opt)
                        if opt.hasArg():
                            opt.processValue(val)
                            current_option = None
                        else:
                             raise UnrecognizedOptionException(f"Unrecognized option: {arg}", arg)
                    else:
                        raise UnrecognizedOptionException(f"Unrecognized option: {arg}", arg)
                elif options.hasOption(arg):
                    opt = options.getOption(arg).clone()
                    if opt.isRequired() and opt.getKey() in expected_opts:
                        expected_opts.remove(opt.getKey())
                    cmd_options.append(opt)
                    current_option = opt if opt.hasArg() else None
                else:
                    if stopAtNonOption:
                        skip_parsing = True
                        cmd_args.append(arg)
                    else:
                        raise UnrecognizedOptionException(f"Unrecognized option: {arg}", arg)
            else:
                if stopAtNonOption:
                    skip_parsing = True
                    cmd_args.append(arg)
                else:
                    cmd_args.append(arg)
            i += 1

        if current_option and current_option.requiresArg():
            raise MissingArgumentException(current_option)
        if expected_opts:
            raise MissingOptionException(expected_opts)
        return CommandLine(cmd_args, cmd_options)