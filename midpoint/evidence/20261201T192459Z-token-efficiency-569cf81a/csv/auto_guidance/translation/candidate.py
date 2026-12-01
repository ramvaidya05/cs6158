import io
import csv
from collections import namedtuple

class CSVParseError(Exception): pass
class IllegalArgumentException(Exception): pass

class Config:
    def __init__(self, settings):
        self.delimiter = settings.get('delimiter', ',')
        self.quote = settings.get('quote', '"')
        self.escape = settings.get('escape', None)
        self.record_separator = settings.get('record_separator', '\r\n')
        self.null_string = settings.get('null_string', None)
        self.quote_mode = settings.get('quote_mode', 'MINIMAL')
        self.ignore_empty_lines = settings.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = settings.get('ignore_surrounding_spaces', False)
        self.trim = settings.get('trim', False)
        if len(self.delimiter) != 1:
            raise IllegalArgumentException("Delimiter must be 1 character")
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException("Quote must be 1 character")
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException("Escape must be 1 character")

def parse_csv(text, config_dict):
    config = Config(config_dict)
    if not text:
        return []
    
    try:
        csv_reader = csv.reader(
            io.StringIO(text),
            delimiter=config.delimiter,
            quotechar=config.quote if config.quote else '\0',
            escapechar=config.escape,
            quoting=csv.QUOTE_MINIMAL if config.quote else csv.QUOTE_NONE,
            skipinitialspace=config.ignore_surrounding_spaces
        )
        
        result = []
        for row in csv_reader:
            processed_row = []
            for field in row:
                if config.trim:
                    field = field.strip()
                if config.null_string is not None and field == config.null_string:
                    processed_row.append(None)
                else:
                    processed_row.append(field)
            result.append(processed_row)
        return result
    except csv.Error as e:
        raise CSVParseError(str(e))

def print_csv(records, config_dict):
    config = Config(config_dict)
    output = io.StringIO()
    
    quoting_map = {
        'ALL': csv.QUOTE_ALL,
        'ALL_NON_NULL': csv.QUOTE_ALL,
        'MINIMAL': csv.QUOTE_MINIMAL,
        'NON_NUMERIC': csv.QUOTE_NONNUMERIC,
        'NONE': csv.QUOTE_NONE
    }
    
    writer = csv.writer(
        output,
        delimiter=config.delimiter,
        quotechar=config.quote if config.quote else '\0',
        escapechar=config.escape,
        quoting=quoting_map.get(config.quote_mode, csv.QUOTE_MINIMAL),
        lineterminator=config.record_separator
    )
    
    for record in records:
        row = []
        for val in record:
            if val is None:
                row.append(config.null_string if config.null_string is not None else "")
            else:
                row.append(str(val))
        writer.writerow(row)
    
    return output.getvalue()