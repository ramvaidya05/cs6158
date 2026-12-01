import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVFormat:
    DEFAULT = {'delimiter': ',', 'quote': '"', 'escape': None, 'record_separator': '\r\n', 'null_string': None, 'quote_mode': 'MINIMAL', 'ignore_empty_lines': True, 'ignore_surrounding_spaces': False, 'trim': False}

    def __init__(self, **kwargs):
        self.config = {**self.DEFAULT, **kwargs}
        self.delimiter = self.config.get('delimiter', ',')
        self.quote = self.config.get('quote', '"')
        self.escape = self.config.get('escape', None)
        self.record_separator = self.config.get('record_separator', '\r\n')
        self.null_string = self.config.get('null_string', None)
        self.quote_mode = self.config.get('quote_mode', 'MINIMAL')
        self.ignore_empty_lines = bool(self.config.get('ignore_empty_lines', True))
        self.ignore_surrounding_spaces = bool(self.config.get('ignore_surrounding_spaces', False))
        self.trim = bool(self.config.get('trim', False))
        self._validate()

    def _validate(self):
        if not self.delimiter or len(self.delimiter) != 1:
            raise IllegalArgumentException("The delimiter cannot be empty or multi-character")
        if self.delimiter in '\r\n':
            raise IllegalArgumentException("The delimiter cannot be a line break")
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException("The quote char must be a single character")
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException("The escape char must be a single character")
        if self.quote and self.quote == self.delimiter:
            raise IllegalArgumentException("The quoteChar character and the delimiter cannot be the same")
        valid_modes = ['ALL', 'ALL_NON_NULL', 'MINIMAL', 'NON_NUMERIC', 'NONE']
        if self.quote_mode not in valid_modes:
            raise IllegalArgumentException(f"Invalid quote_mode: {self.quote_mode}")
        if self.trim and not isinstance(self.trim, bool):
            raise IllegalArgumentException("Trim must be a boolean")

def parse_csv(text, config):
    fmt = CSVFormat(**config)
    records = []
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    i = 0
    n = len(text)
    
    def flush_field(is_last=False):
        val = "".join(current_field)
        if fmt.ignore_surrounding_spaces and not in_quotes:
            val = val.strip()
        if fmt.trim:
            val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string:
            val = None
        current_record.append(val)
        current_field.clear()

    while i < n:
        c = text[i]
        if escaped:
            current_field.append(c)
            escaped = False
        elif fmt.escape and c == fmt.escape:
            escaped = True
        elif fmt.quote and c == fmt.quote:
            if in_quotes and i + 1 < n and text[i+1] == fmt.quote:
                current_field.append(fmt.quote)
                i += 1
            else:
                in_quotes = not in_quotes
        elif not in_quotes and c == fmt.delimiter:
            flush_field()
        elif not in_quotes and (c == '\n' or c == '\r'):
            flush_field()
            if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ""):
                records.append(list(current_record))
            current_record.clear()
            if c == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
        else:
            if in_quotes is False and fmt.ignore_surrounding_spaces and c.isspace() and not current_field:
                pass
            else:
                current_field.append(c)
        i += 1

    if in_quotes:
        raise CSVParseError("EOF reached before encapsulated token finished")
    
    if current_field or current_record:
        flush_field()
        if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ""):
            records.append(list(current_record))
            
    return records

def print_csv(records, config):
    fmt = CSVFormat(**config)
    output = []
    for record in records:
        row = []
        for val in record:
            if val is None:
                s = fmt.null_string if fmt.null_string is not None else ""
            else:
                s = str(val)
            if fmt.quote and (fmt.delimiter in s or (fmt.quote and fmt.quote in s) or '\n' in s or '\r' in s or fmt.quote_mode == 'ALL'):
                s = s.replace(fmt.quote, fmt.quote + fmt.quote)
                s = fmt.quote + s + fmt.quote
            row.append(s)
        output.append(fmt.delimiter.join(row))
    return fmt.record_separator.join(output) + (fmt.record_separator if output else "")