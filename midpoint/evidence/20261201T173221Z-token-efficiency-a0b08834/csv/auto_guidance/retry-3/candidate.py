import collections
import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class QuoteMode:
    ALL = 'ALL'
    ALL_NON_NULL = 'ALL_NON_NULL'
    MINIMAL = 'MINIMAL'
    NON_NUMERIC = 'NON_NUMERIC'
    NONE = 'NONE'

class CSVFormat:
    def __init__(self, **kwargs):
        self.delimiter = kwargs.get('delimiter', ',')
        self.quote = kwargs.get('quote', '"')
        self.escape = kwargs.get('escape', None)
        self.record_separator = kwargs.get('record_separator', '\r\n')
        self.null_string = kwargs.get('null_string', None)
        self.quote_mode = kwargs.get('quote_mode', QuoteMode.MINIMAL)
        self.ignore_empty_lines = kwargs.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = kwargs.get('ignore_surrounding_spaces', False)
        self.trim = kwargs.get('trim', False)
        self._validate()

    def _validate(self):
        if not self.delimiter:
            raise IllegalArgumentException("The delimiter cannot be empty")
        if '\r' in self.delimiter or '\n' in self.delimiter:
            raise IllegalArgumentException("The delimiter cannot be a line break")
        if self.quote and self.quote in self.delimiter:
            raise IllegalArgumentException(f"The quoteChar character and the delimiter cannot be the same ('{self.quote}')")
        if self.escape and self.escape in self.delimiter:
            raise IllegalArgumentException(f"The escape character and the delimiter cannot be the same ('{self.escape}')")

def parse_csv(text, config):
    fmt = CSVFormat(**(config or {}))
    records = []
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    idx = 0
    
    def add_field():
        field = "".join(current_field)
        if fmt.ignore_surrounding_spaces and not in_quotes:
            field = field.strip()
        if fmt.trim:
            field = field.strip()
        if fmt.null_string is not None and field == fmt.null_string:
            field = None
        current_record.append(field)
        current_field.clear()

    while idx < len(text):
        ch = text[idx]
        if escaped:
            current_field.append(ch)
            escaped = False
        elif fmt.escape and ch == fmt.escape:
            if idx + 1 < len(text) and text[idx+1] in (fmt.delimiter, fmt.quote, '\r', '\n', fmt.escape):
                escaped = True
            else:
                current_field.append(ch)
        elif fmt.quote and ch == fmt.quote:
            in_quotes = not in_quotes
        elif not in_quotes and ch == fmt.delimiter:
            add_field()
        elif not in_quotes and ch in ('\r', '\n'):
            add_field()
            if current_record or not fmt.ignore_empty_lines:
                records.append(list(current_record))
            current_record.clear()
            if ch == '\r' and idx + 1 < len(text) and text[idx+1] == '\n':
                idx += 1
        else:
            current_field.append(ch)
        idx += 1

    if current_field or current_record:
        add_field()
        records.append(current_record)
    
    return records

def print_csv(records, config):
    fmt = CSVFormat(**(config or {}))
    output = []
    for record in records:
        row = []
        for val in record:
            if val is None:
                s = fmt.null_string if fmt.null_string is not None else ""
            else:
                s = str(val)
            
            must_quote = (fmt.quote_mode == QuoteMode.ALL) or \
                         (fmt.delimiter in s or fmt.quote in s or '\n' in s or '\r' in s)
            
            if must_quote and fmt.quote:
                s = fmt.quote + s.replace(fmt.quote, fmt.quote + fmt.quote) + fmt.quote
            row.append(s)
        output.append(fmt.delimiter.join(row))
    return fmt.record_separator.join(output) + (fmt.record_separator if output else "")