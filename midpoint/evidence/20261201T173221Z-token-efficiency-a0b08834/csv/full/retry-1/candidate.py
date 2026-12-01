import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def validate_config(config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    comment = config.get('comment', '#')

    if '\n' in delimiter or '\r' in delimiter:
        raise IllegalArgumentException("The delimiter cannot be a line break")

def parse_csv(text, config):
    validate_config(config)
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
    trim = config.get('trim', False)
    ignore_empty_lines = config.get('ignore_empty_lines', True)
    null_string = config.get('null_string', None)

    records = []
    current_record = []
    current_field = io.StringIO()
    in_quotes = False
    escaped = False
    just_closed_quote = False
    
    i = 0
    n = len(text)
    while i < n:
        char = text[i]
        
        if escaped:
            current_field.write(char)
            escaped = False
            just_closed_quote = False
        elif quote and char == quote:
            if in_quotes:
                if i + 1 < n and text[i+1] == quote:
                    current_field.write(quote)
                    i += 1
                else:
                    in_quotes = False
                    just_closed_quote = True
            else:
                if current_field.tell() != 0 and not ignore_surrounding_spaces:
                     raise CSVParseError("Malformed CSV: Quote inside field")
                in_quotes = True
        elif not in_quotes and char == delimiter:
            val = current_field.getvalue()
            if ignore_surrounding_spaces: val = val.strip()
            if trim: val = val.strip()
            if null_string is not None and val == null_string: val = None
            current_record.append(val)
            current_field = io.StringIO()
            just_closed_quote = False
        elif not in_quotes and char in ('\r', '\n'):
            # Handle CRLF or LF
            if char == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
            val = current_field.getvalue()
            if ignore_surrounding_spaces: val = val.strip()
            if trim: val = val.strip()
            if null_string is not None and val == null_string: val = None
            current_record.append(val)
            if not ignore_empty_lines or len(current_record) > 1 or (current_record[0] is not None and current_record[0] != ''):
                records.append(current_record)
            current_record = []
            current_field = io.StringIO()
            just_closed_quote = False
        elif escape and char == escape:
            if i + 1 < n:
                escaped = True
            else:
                raise CSVParseError("Malformed CSV: Trailing escape")
        else:
            if just_closed_quote:
                raise CSVParseError("Malformed CSV: Content after quote")
            current_field.write(char)
        i += 1
        
    if in_quotes:
        raise CSVParseError("Malformed CSV: Unclosed quote")

    # Add last record if exists
    if current_field.tell() > 0 or current_record:
        val = current_field.getvalue()
        if ignore_surrounding_spaces: val = val.strip()
        if trim: val = val.strip()
        if null_string is not None and val == null_string: val = None
        current_record.append(val)
        records.append(current_record)
        
    return records

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    record_separator = config.get('record_separator', '\r\n')
    quote_mode = config.get('quote_mode', 'MINIMAL')
    null_string = config.get('null_string', '')
    trim = config.get('trim', False)

    output = []
    for record in records:
        formatted_fields = []
        for field in record:
            if field is None:
                formatted_fields.append(null_string)
                continue
            
            str_field = str(field)
            if trim: str_field = str_field.strip()
            
            should_quote = False
            if quote_mode == 'ALL':
                should_quote = True
            elif quote_mode == 'MINIMAL':
                if delimiter in str_field or (quote and quote in str_field) or '\n' in str_field or '\r' in str_field:
                    should_quote = True
            
            if should_quote and quote:
                str_field = quote + str_field.replace(quote, quote + quote) + quote
            
            formatted_fields.append(str_field)
        output.append(delimiter.join(formatted_fields))
    
    return record_separator.join(output) + record_separator
