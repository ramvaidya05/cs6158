import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def parse_csv(text, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_empty_lines = config.get('ignore_empty_lines', True)
    ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
    trim = config.get('trim', False)
    null_string = config.get('null_string', None)

    if len(delimiter) != 1 or delimiter in ('\r', '\n'):
        raise IllegalArgumentException("The delimiter cannot be a line break and must be one character")

    records = []
    current_record = []
    current_field = io.StringIO()
    in_quotes = False
    escaped = False
    i = 0
    length = len(text)

    def add_field(field_val):
        if ignore_surrounding_spaces and not in_quotes:
            field_val = field_val.strip()
        if trim:
            field_val = field_val.strip()
        if null_string is not None and field_val == null_string:
            field_val = None
        current_record.append(field_val)

    while i < length:
        char = text[i]

        if escaped:
            current_field.write(char)
            escaped = False
        elif escape and char == escape:
            if i + 1 < length:
                escaped = True
            else:
                raise CSVParseError("Escape character at end of input")
        elif quote and char == quote:
            if in_quotes and i + 1 < length and text[i+1] == quote:
                current_field.write(quote)
                i += 1
            else:
                in_quotes = not in_quotes
        elif not in_quotes and char == delimiter:
            add_field(current_field.getvalue())
            current_field = io.StringIO()
        elif not in_quotes and char in ('\r', '\n'):
            if char == '\r' and i + 1 < length and text[i+1] == '\n':
                i += 1
            add_field(current_field.getvalue())
            if not ignore_empty_lines or len(current_record) > 1 or (current_record and current_record[0] != '' and current_record[0] is not None):
                records.append(current_record)
            current_record = []
            current_field = io.StringIO()
        else:
            current_field.write(char)
        i += 1

    if in_quotes:
        raise CSVParseError("Unclosed quote")

    if current_field.tell() > 0 or current_record:
        add_field(current_field.getvalue())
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
            if trim:
                str_field = str_field.strip()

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