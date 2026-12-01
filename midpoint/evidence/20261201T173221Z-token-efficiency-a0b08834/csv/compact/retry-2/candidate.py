import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def parse_csv(text, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_empty_lines = config.get('ignore_empty_lines', False)
    ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
    trim = config.get('trim', False)
    null_string = config.get('null_string', None)

    records = []
    current_record = []
    current_field = []
    in_quotes = False
    escaped = False
    
    i = 0
    n = len(text)
    
    def is_line_break(index):
        if index >= n: return False
        if text[index] == '\r': return True
        if text[index] == '\n': return True
        return False

    def handle_field_end():
        val = ''.join(current_field)
        if ignore_surrounding_spaces:
            val = val.strip()
        if trim:
            val = val.strip()
        if null_string is not None and val == null_string:
            val = None
        current_record.append(val)
        current_field.clear()

    def handle_record_end():
        handle_field_end()
        if not (ignore_empty_lines and len(current_record) == 1 and current_record[0] == ''):
            records.append(list(current_record))
        current_record.clear()

    if n == 0:
        return []

    while i < n:
        char = text[i]
        
        if escaped:
            current_field.append(char)
            escaped = False
        elif quote is not None and char == quote:
            in_quotes = not in_quotes
        elif escape is not None and char == escape and not in_quotes:
            escaped = True
        elif not in_quotes and char == delimiter:
            handle_field_end()
        elif not in_quotes and (char == '\n' or char == '\r'):
            if char == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
            handle_record_end()
        else:
            current_field.append(char)
        i += 1
        
    if current_field or current_record:
        handle_record_end()
        
    return records

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    record_separator = config.get('record_separator', '\r\n')
    null_string = config.get('null_string', '')
    
    result = []
    for record in records:
        formatted_fields = []
        for field in record:
            if field is None:
                formatted_fields.append(null_string)
            else:
                f = str(field)
                needs_quote = False
                if delimiter in f or (quote and quote in f) or (escape and escape in f) or '\n' in f or '\r' in f:
                    needs_quote = True
                
                if needs_quote:
                    if escape:
                        f = f.replace(escape, escape + escape)
                    if quote:
                        f = f.replace(quote, escape + quote if escape else quote + quote)
                    f = quote + f + quote
                formatted_fields.append(f)
        result.append(delimiter.join(formatted_fields))
        
    return record_separator.join(result) + (record_separator if records else '')