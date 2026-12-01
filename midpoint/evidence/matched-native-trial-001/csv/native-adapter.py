import sys
sys.path.insert(0,'/package')
from src.main.org.apache.commons.csv.CSVFormat import CSVFormat
from src.main.org.apache.commons.csv.CSVParser import CSVParser
from src.main.org.apache.commons.csv.CSVPrinter import CSVPrinter
from src.main.org.apache.commons.csv.QuoteMode import QuoteMode
import io
from src.main.org.apache.commons.csv.CSVFormat import Builder

class CSVParseError(Exception):
    pass


class IllegalArgumentException(Exception):
    pass


def _alphatrans_format(config):
    builder = Builder.create1(CSVFormat.DEFAULT)
    if "delimiter" in config:
        builder.setDelimiter0(config["delimiter"])
    if "quote" in config:
        builder.setQuote1(config["quote"])
    if "escape" in config:
        builder.setEscape1(config["escape"])
    if "record_separator" in config:
        builder.setRecordSeparator1(config["record_separator"])
    if "null_string" in config:
        builder.setNullString(config["null_string"])
    if "quote_mode" in config:
        builder.setQuoteMode(QuoteMode[config["quote_mode"]])
    if "ignore_empty_lines" in config:
        builder.setIgnoreEmptyLines(config["ignore_empty_lines"])
    if "ignore_surrounding_spaces" in config:
        builder.setIgnoreSurroundingSpaces(config["ignore_surrounding_spaces"])
    if "trim" in config:
        builder.setTrim(config["trim"])
    return builder.build()


def parse_csv(text, config):
    try:
        return [record.toList() for record in CSVParser.parse4(text, _alphatrans_format(config)).getRecords()]
    except OSError as exc:
        raise CSVParseError(str(exc)) from exc
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc


def print_csv(records, config):
    try:
        out = io.StringIO()
        printer = CSVPrinter(out, _alphatrans_format(config))
        for record in records:
            printer.printRecord0(record)
        return out.getvalue()
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc
