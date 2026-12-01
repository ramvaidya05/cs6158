import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVFormat:
    def __init__(self, config=None):
        self.config = config or {}
        self.delimiter = self.config.get('delimiter', ',')
        self.quote = self.config.get('quote', '"')
        self.escape = self.config.get('escape', None)
        self.record_separator = self.config.get('record_separator', '\r\n')
        self.null_string = self.config.get('null_string', None)
        self.quote_mode = self.config.get('quote_mode', 'MINIMAL')
        self.ignore_empty_lines = self.config.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = self.config.get('ignore_surrounding_spaces', False)
        self.trim = self.config.get('trim', False)
        
        if not isinstance(self.ignore_empty_lines, bool) or not isinstance(self.ignore_surrounding_spaces, bool) or not isinstance(self.trim, bool):
             raise IllegalArgumentException('Boolean settings must be boolean')
        
        if self.delimiter in ('\r', '\n'):
            raise IllegalArgumentException('The delimiter cannot be a line break')
        if len(self.delimiter) != 1:
            raise IllegalArgumentException('The delimiter must be one character')
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException('Quote must be one character')
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException('Escape must be one character')

def parse_csv(text, config=None):
    fmt = CSVFormat(config)
    records = []
    current_record = []
    field = []
    
    idx = 0
    length = len(text)
    in_quotes = False
    escaped = False

    while idx < length:
        char = text[idx]
        
        if escaped:
            field.append(char)
            escaped = False
        elif fmt.escape and char == fmt.escape:
            if idx + 1 < length:
                escaped = True
            else:
                raise CSVParseError('EOF reached in escape sequence')
        elif fmt.quote and char == fmt.quote:
            if in_quotes:
                if idx + 1 < length and text[idx + 1] == fmt.quote:
                    field.append(fmt.quote)
                    idx += 1
                else:
                    in_quotes = False
            else:
                if field and not all(c.isspace() for c in field):
                    raise CSVParseError('Unexpected quote')
                in_quotes = True
                field = []
        elif not in_quotes and char == fmt.delimiter:
            val = ''.join(field)
            if fmt.ignore_surrounding_spaces and not in_quotes:
                val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string:
                val = None
            current_record.append(val)
            field = []
        elif not in_quotes and (char == '\n' or char == '\r'):
            val = ''.join(field)
            if fmt.ignore_surrounding_spaces and not in_quotes:
                val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string:
                val = None
            current_record.append(val)
            
            if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == '' and not field):
                records.append(current_record)
            current_record = []
            field = []
            if char == '\r' and idx + 1 < length and text[idx+1] == '\n':
                idx += 1
        else:
            field.append(char)
        idx += 1
        
    if in_quotes:
        raise CSVParseError('Unclosed quote')
        
    if field or current_record:
        val = ''.join(field)
        if fmt.ignore_surrounding_spaces and not in_quotes:
             val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string:
            val = None
        current_record.append(val)
        records.append(current_record)
        
    return records

def print_csv(records, config=None):
    fmt = CSVFormat(config)
    out = io.StringIO()
    for record in records:
        row_str = []
        for i, val in enumerate(record):
            if val is None:
                s = fmt.null_string if fmt.null_string is not None else ''
            else:
                s = str(val)
            
            if fmt.trim:
                s = s.strip()
                
            quote = False
            if fmt.quote_mode == 'ALL' or (fmt.quote_mode == 'ALL_NON_NULL' and val is not None):
                quote = True
            elif fmt.quote_mode == 'MINIMAL':
                if fmt.delimiter in s or fmt.quote in s or '\r' in s or '\n' in s:
                    quote = True
            elif fmt.quote_mode == 'NON_NUMERIC':
                try:
                    float(s)
                except ValueError:
                    quote = True
            
            if quote:
                s = fmt.quote + s.replace(fmt.quote, fmt.quote + fmt.quote) + fmt.quote
            elif fmt.escape:
                 s = s.replace(fmt.escape, fmt.escape + fmt.escape).replace(fmt.delimiter, fmt.escape + fmt.delimiter)
            
            row_str.append(s)
        out.write(fmt.delimiter.join(row_str) + fmt.record_separator)
    return out.getvalue()