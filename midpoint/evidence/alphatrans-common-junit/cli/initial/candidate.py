class OptionValidator:
    @staticmethod
    def is_valid_char(c):
        return c.isalnum() or c == '_'

    @staticmethod
    def is_valid_opt(c):
        return OptionValidator.is_valid_char(c) or c in ('?', '@')

    @staticmethod
    def validate(option):
        if option is None:
            return None
        if len(option) == 1:
            ch = option[0]
            if not OptionValidator.is_valid_opt(ch):
                raise ValueError(f"Illegal option name '{ch}'")
        else:
            for ch in option:
                if not OptionValidator.is_valid_char(ch):
                    raise ValueError(f"The option '{option}' contains an illegal character : '{ch}'")
        return option


class Util:
    @staticmethod
    def strip_leading_hyphens(s):
        if s is None:
            return None
        if s.startswith("--"):
            return s[2:]
        if s.startswith("-"):
            return s[1:]
        return s


class Option:
    UNINITIALIZED = -1
    UNLIMITED_VALUES = -2

    def __init__(self, constructor_id=-1, option=None, long_option=None, description=None, has_arg=False, builder=None):
        self.values = []
        if constructor_id == -1:
            self.arg_name = None
            self.description = ""
            self.long_option = None
            self.arg_count = 1
            self.option = None
            self.optional_arg = False
            self.required = False
            self.type = None
            self.valuesep = '\0'
        elif constructor_id == 0:
            self.arg_name = None
            self.option = OptionValidator.validate(option)
            self.long_option = long_option
            self.arg_count = 1 if has_arg else Option.UNINITIALIZED
            self.description = description
            self.optional_arg = False
            self.required = False
            self.type = str
            self.valuesep = '\0'
        else:
            self.arg_name = builder.arg_name
            self.description = builder.description
            self.long_option = builder.long_option
            self.arg_count = builder.arg_count
            self.option = builder.option
            self.optional_arg = builder.optional_arg
            self.required = builder.required
            self.type = builder.type
            self.valuesep = builder.value_separator

    @classmethod
    def Option1(cls, option, description):
        return cls(0, option, None, description, False, None)

    @classmethod
    def Option2(cls, option, has_arg, description):
        return cls(0, option, None, description, has_arg, None)

    def getKey(self):
        return self.long_option if self.option is None else self.option

    def getOpt(self):
        return self.option

    def getLongOpt(self):
        return self.long_option

    def hasLongOpt(self):
        return self.long_option is not None

    def getDescription(self):
        return self.description

    def setDescription(self, description):
        self.description = description

    def getArgName(self):
        return self.arg_name

    def setArgName(self, argName):
        self.arg_name = argName

    def hasArgName(self):
        return self.arg_name is not None and len(self.arg_name) > 0

    def setArgs(self, num):
        self.arg_count = num

    def getArgs(self):
        return self.arg_count

    def hasArg(self):
        return self.arg_count > 0 or self.arg_count == Option.UNLIMITED_VALUES

    def hasArgs(self):
        return self.arg_count > 1 or self.arg_count == Option.UNLIMITED_VALUES

    def hasOptionalArg(self):
        return self.optional_arg

    def acceptsArg(self):
        return (self.hasArg() or self.hasArgs() or self.hasOptionalArg()) and (self.arg_count <= 0 or len(self.values) < self.arg_count)

    def _add(self, value):
        if not self.acceptsArg():
            raise RuntimeError("Cannot add value, list full.")
        self.values.append(value)

    def addValueForProcessing(self, value):
        if self.arg_count == Option.UNINITIALIZED:
            raise RuntimeError("NO_ARGS_ALLOWED")
        self._process_value(value)

    def _process_value(self, value):
        if self.hasValueSeparator():
            sep = self.getValueSeparator()
            index = value.find(sep)
            while index != -1:
                if len(self.values) == self.arg_count - 1:
                    break
                self._add(value[:index])
                value = value[index + 1:]
                index = value.find(sep)
        self._add(value)

    def hasValueSeparator(self):
        return ord(self.valuesep) > 0 if isinstance(self.valuesep, str) else self.valuesep > 0

    def getValueSeparator(self):
        return self.valuesep

    def hasNoValues(self):
        return len(self.values) == 0

    def getValue0(self):
        return None if self.hasNoValues() else self.values[0]

    def getValue1(self, index):
        return None if self.hasNoValues() else self.values[index]

    def getValue2(self, defaultValue):
        val = self.getValue0()
        return val if val is not None else defaultValue

    def getValues(self):
        return None if self.hasNoValues() else list(self.values)

    def isRequired(self):
        return self.required

    def setRequired(self, required):
        self.required = required


class Options:
    def __init__(self):
        self.short_opts = {}
        self.long_opts = {}
        self.required_opts = []
        self.option_groups = {}

    def addOption0(self, opt):
        key = opt.getKey()
        if opt.hasLongOpt():
            self.long_opts[opt.getLongOpt()] = opt
        if opt.isRequired():
            if key in self.required_opts:
                self.required_opts.remove(key)
            self.required_opts.append(key)
        self.short_opts[key] = opt
        return self

    def addOption1(self, opt, hasArg, description):
        return self.addOption3(opt, None, hasArg, description)

    def addOption2(self, opt, description):
        return self.addOption3(opt, None, False, description)

    def addOption3(self, opt, longOpt, hasArg, description):
        self.addOption0(Option(0, opt, longOpt, description, hasArg, None))
        return self

    def hasOption(self, opt):
        opt = Util.strip_leading_hyphens(opt)
        return opt in self.short_opts or opt in self.long_opts

    def getOption(self, opt):
        opt = Util.strip_leading_hyphens(opt)
        if opt in self.short_opts:
            return self.short_opts[opt]
        return self.long_opts.get(opt)
