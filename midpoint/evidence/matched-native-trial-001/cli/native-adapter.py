import sys
sys.path.insert(0,'/package')
from src.main.org.apache.commons.cli.Option import Option as AT_Option
from src.main.org.apache.commons.cli.Options import Options as AT_Options
from src.main.org.apache.commons.cli.DefaultParser import DefaultParser as AT_DefaultParser
from src.main.org.apache.commons.cli.CommandLine import CommandLine as AT_CommandLine
from src.main.org.apache.commons.cli.OptionGroup import OptionGroup as AT_OptionGroup

_AT_WRAPPED = {}


def _register(value, adapter):
    _AT_WRAPPED[id(value)] = (value, adapter)
    return adapter


def _wrap(value, adapter_cls):
    if value is None:
        return None
    found = _AT_WRAPPED.get(id(value))
    if found is not None and found[0] is value:
        return found[1]
    adapter = adapter_cls.__new__(adapter_cls)
    adapter._at = value
    return _register(value, adapter)


def _strings(value):
    if value is None or isinstance(value, (str, list)):
        return value
    return list(value)


class Option:
    def __init__(self, opt, longOpt, hasArg, description):
        self._at = AT_Option(0, opt, longOpt, description, hasArg, None)
        _register(self._at, self)

    def getOpt(self):
        return self._at.getOpt()

    def getLongOpt(self):
        return self._at.getLongOpt()

    def hasArg(self):
        return self._at.hasArg()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def getValue(self):
        return self._at.getValue0()

    def getValues(self):
        return _strings(self._at.getValues())

    def getDescription(self):
        return self._at.getDescription()

    def setDescription(self, description):
        self._at.setDescription(description)

    def getArgName(self):
        return self._at.getArgName()

    def setArgName(self, argName):
        self._at.setArgName(argName)

    def hasLongOpt(self):
        return self._at.hasLongOpt()

    def hasOptionalArg(self):
        return self._at.hasOptionalArg()

    def setOptionalArg(self, optionalArg):
        self._at.setOptionalArg(optionalArg)

    def getArgs(self):
        return self._at.getArgs()

    def setArgs(self, num):
        self._at.setArgs(num)


class Options:
    def __init__(self):
        self._at = AT_Options()
        _register(self._at, self)

    def addOption(self, opt):
        return _wrap(self._at.addOption0(opt._at), Options)

    def hasOption(self, opt):
        return self._at.hasOption(opt)

    def getRequiredOptions(self):
        value = self._at.getRequiredOptions()
        if value is None:
            return None
        return [v if isinstance(v, str) else _wrap(v, OptionGroup) for v in value]

    def getMatchingOptions(self, opt):
        return _strings(self._at.getMatchingOptions(opt))

    def addOptionGroup(self, group):
        return _wrap(self._at.addOptionGroup(group._at), Options)


class DefaultParser:
    def __init__(self, allowPartialMatching):
        self._at = AT_DefaultParser(0, allowPartialMatching, None)
        _register(self._at, self)

    def parse(self, options, arguments, stopAtNonOption):
        return _wrap(self._at.parse1(options._at, list(arguments), stopAtNonOption), CommandLine)


class CommandLine:
    def hasOption(self, opt):
        return self._at.hasOption2(opt)

    def getOptionValue(self, opt):
        return self._at.getOptionValue4(opt)

    def getOptionValues(self, opt):
        return _strings(self._at.getOptionValues2(opt))

    def getArgs(self):
        return _strings(self._at.getArgs())


class OptionGroup:
    def __init__(self):
        self._at = AT_OptionGroup()
        _register(self._at, self)

    def addOption(self, option):
        return _wrap(self._at.addOption(option._at), OptionGroup)

    def getNames(self):
        return _strings(self._at.getNames())

    def getSelected(self):
        return self._at.getSelected()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def setSelected(self, option):
        self._at.setSelected(None if option is None else option._at)
