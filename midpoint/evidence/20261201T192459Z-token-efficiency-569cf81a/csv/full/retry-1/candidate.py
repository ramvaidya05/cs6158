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

        if len(self.delimiter) != 1:
            raise IllegalArgumentException('Delimiter must be one character')
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException('Quote must be one character')
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException('Escape must be one character')

def parse_csv(text, config=None):
    fmt = CSVFormat(config)
    records = []
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    
    idx = 0
    length = len(text)
    
    while idx < length:
        char = text[idx]
        
        if escaped:
            current_field.append(char)
            escaped = False
        elif fmt.escape and char == fmt.escape:
            escaped = True
        elif fmt.quote and char == fmt.quote:
            in_quotes = not in_quotes
        elif not in_quotes and char == fmt.delimiter:
            val = ''.join(current_field)
            if fmt.trim: val = val.strip()
            if fmt.ignore_surrounding_spaces: val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string: val = None
            current_record.append(val)
            current_field = []
        elif not in_quotes and (char == '\r' or char == '\n'):
            # Handle newline
            if char == '\r' and idx + 1 < length and text[idx+1] == '\n':
                idx += 1
            
            val = ''.join(current_field)
            if fmt.trim: val = val.strip()
            if fmt.ignore_surrounding_spaces: val = val.strip()
            if fmt.null_string is not None and val == fmt.null_string: val = None
            current_record.append(val)
            
            if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ''):
                records.append(list(current_record))
            current_record = []
            current_field = []
        else:
            current_field.append(char)
        idx += 1

    if current_field or current_record:
        val = ''.join(current_field)
        if fmt.trim: val = val.strip()
        if fmt.ignore_surrounding_spaces: val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string: val = None
        current_record.append(val)
        records.append(list(current_record))
        
    return records

def print_csv(records, config=None):
    fmt = CSVFormat(config)
    output = []

    for record in records:
        row_strs = []
        for field in record:
            val = str(field) if field is not None else (fmt.null_string if fmt.null_string is not None else '')
            if fmt.trim: val = val.strip()
                
            needs_quote = False
            if fmt.quote_mode == 'ALL':
                needs_quote = True
            elif fmt.quote_mode == 'MINIMAL':
                if (fmt.delimiter in val or (fmt.quote and fmt.quote in val) or '\r' in val or '\n' in val):
                    needs_quote = True
            elif fmt.quote_mode == 'NON_NUMERIC':
                try:
                    float(val)
                except ValueError:
                    needs_quote = True
            elif fmt.quote_mode == 'ALL_NON_NULL':
                if field is not None:
                    needs_quote = True

            if needs_quote and fmt.quote:
                val = val.replace(fmt.quote, fmt.quote + fmt.quote)
                val = fmt.quote + val + fmt.quote
            elif fmt.escape:
                val = val.replace(fmt.escape, fmt.escape + fmt.escape)
                if fmt.delimiter in val:
                     val = val.replace(fmt.delimiter, fmt.escape + fmt.delimiter)
            
            row_strs.append(val)
        
        output.append(fmt.delimiter.join(row_strs))
        
    return fmt.record_separator.join(output) + fmt.record_separator