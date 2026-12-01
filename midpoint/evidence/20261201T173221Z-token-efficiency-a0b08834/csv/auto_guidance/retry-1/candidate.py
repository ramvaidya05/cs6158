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
        if len(self.delimiter) == 0:
            raise IllegalArgumentException("The delimiter cannot be empty")
        if '\r' in self.delimiter or '\n' in self.delimiter:
            raise IllegalArgumentException("The delimiter cannot be a line break")

def parse_csv(text, config=None):
    config = config or {}
    fmt = CSVFormat(**config)
    records = []
    current_record = []
    current_field = []
    
    i = 0
    n = len(text)
    in_quotes = False
    escaped = False

    def get_char(idx):
        return text[idx] if idx < n else None

    while i < n:
        ch = text[i]
        
        if escaped:
            current_field.append(ch)
            escaped = False
        elif fmt.escape and ch == fmt.escape:
            escaped = True
        elif fmt.quote and ch == fmt.quote:
            if in_quotes and i + 1 < n and text[i+1] == fmt.quote:
                current_field.append(fmt.quote)
                i += 1
            else:
                in_quotes = not in_quotes
        elif not in_quotes and ch == fmt.delimiter:
            val = "".join(current_field)
            if fmt.trim: val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string: val = None
            current_record.append(val)
            current_field = []
        elif not in_quotes and (ch == '\n' or ch == '\r'):
            val = "".join(current_field)
            if fmt.trim: val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string: val = None
            current_record.append(val)
            records.append(current_record)
            current_record = []
            current_field = []
            if ch == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
        else:
            current_field.append(ch)
        i += 1

    if current_field or current_record:
        val = "".join(current_field)
        if fmt.trim: val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string: val = None
        current_record.append(val)
        records.append(current_record)

    if fmt.ignore_empty_lines:
        records = [r for r in records if not (len(r) == 1 and r[0] == "")]

    return records

def print_csv(records, config=None):
    config = config or {}
    fmt = CSVFormat(**config)
    out = io.StringIO()
    for record in records:
        row = []
        for val in record:
            if val is None:
                row.append(fmt.null_string if fmt.null_string is not None else "")
            else:
                s = str(val)
                needs_quote = fmt.quote and (fmt.quote in s or fmt.delimiter in s or '\n' in s or '\r' in s)
                if needs_quote:
                    s = f"{fmt.quote}{s.replace(fmt.quote, fmt.quote + fmt.quote)}{fmt.quote}"
                row.append(s)
        out.write(fmt.delimiter.join(row) + fmt.record_separator)
    return out.getvalue()