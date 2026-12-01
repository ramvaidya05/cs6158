import io

class CSVParseError(Exception): pass
class IllegalArgumentException(Exception): pass

class CSVFormat:
    def __init__(self, **kwargs):
        self.delimiter = kwargs.get('delimiter', ',')
        self.quote = kwargs.get('quote', '"')
        self.escape = kwargs.get('escape', None)
        self.record_separator = kwargs.get('record_separator', '\r\n')
        self.null_string = kwargs.get('null_string', None)
        self.quote_mode = kwargs.get('quote_mode', 'MINIMAL')
        self.ignore_empty_lines = kwargs.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = kwargs.get('ignore_surrounding_spaces', False)
        self.trim = kwargs.get('trim', False)
        self._validate()

    def _validate(self):
        if len(self.delimiter) != 1:
            raise IllegalArgumentException("Delimiter must be a single character")
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException("Quote must be a single character")
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException("Escape must be a single character")

def parse_csv(text, config):
    fmt = CSVFormat(**config)
    records = []
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    i = 0
    
    while i < len(text):
        char = text[i]
        
        if escaped:
            current_field.append(char)
            escaped = False
        elif fmt.escape and char == fmt.escape:
            escaped = True
        elif fmt.quote and char == fmt.quote:
            in_quotes = not in_quotes
        elif not in_quotes and char == fmt.delimiter:
            val = "".join(current_field)
            if fmt.null_string and val == fmt.null_string:
                current_record.append(None)
            else:
                current_record.append(val)
            current_field = []
        elif not in_quotes and char in ('\n', '\r'):
            val = "".join(current_field)
            if fmt.null_string and val == fmt.null_string:
                current_record.append(None)
            else:
                current_record.append(val)
            records.append(current_record)
            current_record = []
            current_field = []
            if char == '\r' and i + 1 < len(text) and text[i+1] == '\n':
                i += 1
        else:
            current_field.append(char)
        i += 1
    
    if current_field or current_record:
        val = "".join(current_field)
        if fmt.null_string and val == fmt.null_string:
            current_record.append(None)
        else:
            current_record.append(val)
        records.append(current_record)
        
    return records

def print_csv(records, config):
    fmt = CSVFormat(**config)
    output = []
    for record in records:
        formatted_fields = []
        for field in record:
            if field is None:
                formatted_fields.append(fmt.null_string if fmt.null_string is not None else "")
            else:
                s = str(field)
                if fmt.quote and (fmt.quote_mode == 'ALL' or fmt.delimiter in s or fmt.quote in s or '\n' in s or '\r' in s):
                    s = s.replace(fmt.quote, fmt.quote + fmt.quote)
                    s = fmt.quote + s + fmt.quote
                formatted_fields.append(s)
        output.append(fmt.delimiter.join(formatted_fields))
    return fmt.record_separator.join(output) + fmt.record_separator