import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVFormat:
    def __init__(self, config=None):
        config = config or {}
        self.delimiter = config.get('delimiter', ',')
        self.quote = config.get('quote', '"')
        self.escape = config.get('escape', None)
        self.record_separator = config.get('record_separator', '\r\n')
        self.null_string = config.get('null_string', None)
        self.quote_mode = config.get('quote_mode', 'MINIMAL')
        self.ignore_empty_lines = config.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
        self.trim = config.get('trim', False)

        if len(self.delimiter) != 1:
            raise IllegalArgumentException('Delimiter must be one character')

        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException('Quote must be one character')

        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException('Escape must be one character')

def parse_csv(text, config=None):
    fmt = CSVFormat(config)
    records = []
    reader = io.StringIO(text)
    
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    
    def add_field():
        val = ''.join(current_field)
        if fmt.trim:
            val = val.strip()
        if fmt.ignore_surrounding_spaces and not in_quotes:
            val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string:
            val = None
        current_record.append(val)
        current_field.clear()

    char = reader.read(1)
    while char:
        if escaped:
            current_field.append(char)
            escaped = False
        elif fmt.escape and char == fmt.escape:
            escaped = True
        elif fmt.quote and char == fmt.quote:
            in_quotes = not in_quotes
        elif not in_quotes and char == fmt.delimiter:
            add_field()
        elif not in_quotes and (char == '\r' or char == '\n'):
            # Handle CRLF or LF or CR
            next_char = reader.read(1)
            if char == '\r' and next_char == '\n':
                pass # CRLF handled
            else:
                # Put back if not part of newline
                reader.seek(reader.tell() - 1)
            
            add_field()
            if not (fmt.ignore_empty_lines and len(current_record) == 1 and current_record[0] == ''):
                records.append(list(current_record))
            current_record.clear()
        else:
            current_field.append(char)
        
        char = reader.read(1)

    # Add final field/record if exists
    if current_field or current_record:
        add_field()
        records.append(list(current_record))
        
    return records

def print_csv(records, config=None):
    fmt = CSVFormat(config)
    output = io.StringIO()

    for record in records:
        row_strs = []
        for field in record:
            val = field
            if val is None:
                val = fmt.null_string if fmt.null_string is not None else ''
            else:
                val = str(val)
            
            if fmt.trim:
                val = val.strip()
                
            needs_quote = False
            if fmt.quote_mode == 'ALL':
                needs_quote = True
            elif fmt.quote_mode == 'MINIMAL':
                if (fmt.delimiter in val or (fmt.quote and fmt.quote in val) or 
                    '\r' in val or '\n' in val):
                    needs_quote = True
            elif fmt.quote_mode == 'NON_NUMERIC':
                try:
                    float(val)
                except ValueError:
                    needs_quote = True
            elif fmt.quote_mode == 'ALL_NON_NULL':
                if val is not None:
                    needs_quote = True

            if needs_quote and fmt.quote:
                val = val.replace(fmt.quote, fmt.escape + fmt.quote if fmt.escape else fmt.quote + fmt.quote)
                val = fmt.quote + val + fmt.quote
            elif fmt.escape:
                val = val.replace(fmt.escape, fmt.escape + fmt.escape)
                if fmt.delimiter in val:
                     val = val.replace(fmt.delimiter, fmt.escape + fmt.delimiter)
            
            row_strs.append(val)
        
        output.write(fmt.delimiter.join(row_strs) + fmt.record_separator)
        
    return output.getvalue()