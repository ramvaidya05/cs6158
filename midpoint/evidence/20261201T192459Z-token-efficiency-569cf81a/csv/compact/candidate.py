import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVFormat:
    DEFAULT_CONFIG = {
        'delimiter': ',',
        'quote': '"',
        'escape': None,
        'record_separator': '\r\n',
        'null_string': None,
        'quote_mode': 'MINIMAL',
        'ignore_empty_lines': True,
        'ignore_surrounding_spaces': False,
        'trim': False
    }

    def __init__(self, **kwargs):
        self.config = {**self.DEFAULT_CONFIG, **kwargs}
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
        if not self.delimiter:
            raise IllegalArgumentException("The delimiter cannot be empty")
        if '\r' in self.delimiter or '\n' in self.delimiter:
            raise IllegalArgumentException("The delimiter cannot be a line break")
        if self.quote is not None and len(self.quote) != 1:
            raise IllegalArgumentException("The quote char must be a single character")
        if self.escape is not None and len(self.escape) != 1:
            raise IllegalArgumentException("The escape char must be a single character")
        if self.quote is not None and self.quote == self.delimiter:
            raise IllegalArgumentException("The quoteChar character and the delimiter cannot be the same")
        valid_modes = ['ALL', 'ALL_NON_NULL', 'MINIMAL', 'NON_NUMERIC', 'NONE']
        if self.quote_mode not in valid_modes:
            raise IllegalArgumentException(f"Invalid quote_mode: {self.quote_mode}")

def parse_csv(text, config):
    fmt = CSVFormat(**config)
    records = []
    current_record = []
    current_field = []
    
    i = 0
    n = len(text)
    in_quotes = False
    escaped = False
    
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
            val = "".join(current_field)
            if fmt.ignore_surrounding_spaces:
                val = val.strip()
            if fmt.trim:
                val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string:
                val = None
            current_record.append(val)
            current_field = []
        elif not in_quotes and (c == '\n' or c == '\r'):
            val = "".join(current_field)
            if fmt.ignore_surrounding_spaces:
                val = val.strip()
            if fmt.trim:
                val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string:
                val = None
            current_record.append(val)
            
            if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ""):
                records.append(current_record)
            current_record = []
            current_field = []
            if c == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
        else:
            if fmt.ignore_surrounding_spaces and not in_quotes and c.isspace() and not current_field:
                pass
            else:
                current_field.append(c)
        i += 1
        
    if in_quotes:
        raise CSVParseError("EOF reached before encapsulated token finished")
    
    if current_field or current_record:
        val = "".join(current_field)
        if fmt.ignore_surrounding_spaces:
            val = val.strip()
        if fmt.trim:
            val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string:
            val = None
        current_record.append(val)
        if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ""):
            records.append(current_record)
            
    return records

def print_csv(records, config):
    fmt = CSVFormat(**config)
    out = io.StringIO()
    for record in records:
        row = []
        for val in record:
            if val is None:
                s = fmt.null_string if fmt.null_string is not None else ""
            else:
                s = str(val)
            
            should_quote = False
            if fmt.quote_mode == 'ALL':
                should_quote = True
            elif fmt.quote_mode == 'ALL_NON_NULL' and val is not None:
                should_quote = True
            elif fmt.quote_mode == 'NON_NUMERIC':
                try:
                    float(s)
                    should_quote = False
                except ValueError:
                    should_quote = True
            elif fmt.quote_mode == 'MINIMAL':
                if fmt.delimiter in s or fmt.quote in s or '\n' in s or '\r' in s or (fmt.escape and fmt.escape in s):
                    should_quote = True
            
            if fmt.quote and should_quote:
                s = s.replace(fmt.quote, fmt.quote + fmt.quote)
                s = fmt.quote + s + fmt.quote
            elif fmt.escape and not fmt.quote and fmt.quote_mode != 'NONE':
                 s = s.replace(fmt.delimiter, fmt.escape + fmt.delimiter).replace('\n', fmt.escape + 'n').replace('\r', fmt.escape + 'r')
            
            row.append(s)
        out.write(fmt.delimiter.join(row) + fmt.record_separator)
    return out.getvalue()