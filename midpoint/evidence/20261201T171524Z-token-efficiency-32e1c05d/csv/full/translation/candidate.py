import io

class CSVParseError(Exception): pass
class IllegalArgumentException(Exception): pass

DEFAULT_CONFIG = {
    'delimiter': ',',
    'quote': '"',
    'escape': None,
    'record_separator': '\r\n',
    'null_string': None,
    'quote_mode': 'MINIMAL',
    'ignore_empty_lines': True,
    'ignore_surrounding_spaces': False,
    'trim': False,
    'skip_header_record': False
}

def parse_csv(text, config=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    delimiter = cfg['delimiter']
    quote = cfg['quote']
    escape = cfg['escape']
    null_string = cfg['null_string']
    ignore_surrounding_spaces = cfg['ignore_surrounding_spaces']
    ignore_empty_lines = cfg['ignore_empty_lines']
    trim = cfg['trim']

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
        elif escape is not None and char == escape:
            escaped = True
        elif quote is not None and char == quote:
            in_quotes = not in_quotes
        elif not in_quotes and char == delimiter:
            field = "".join(current_field)
            if trim: field = field.strip()
            if ignore_surrounding_spaces: field = field.strip()
            if null_string is not None and field == null_string: field = None
            current_record.append(field)
            current_field = []
        elif not in_quotes and char in ('\n', '\r'):
            # Handle record separator
            if char == '\r' and idx + 1 < length and text[idx+1] == '\n':
                idx += 1
            field = "".join(current_field)
            if trim: field = field.strip()
            if ignore_surrounding_spaces: field = field.strip()
            if null_string is not None and field == null_string: field = None
            current_record.append(field)
            records.append(current_record)
            current_record = []
            current_field = []
        else:
            current_field.append(char)
        idx += 1
        
    if current_field or current_record:
        field = "".join(current_field)
        if trim: field = field.strip()
        if ignore_surrounding_spaces: field = field.strip()
        if null_string is not None and field == null_string: field = None
        current_record.append(field)
        records.append(current_record)
        
    return records

def print_csv(records, config=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    delimiter = cfg['delimiter']
    quote = cfg['quote']
    escape = cfg['escape']
    null_string = cfg['null_string']
    record_separator = cfg['record_separator']
    quote_mode = cfg['quote_mode']
    trim = cfg['trim']
    
    output = []
    for record in records:
        row = []
        for val in record:
            if val is None:
                row.append(null_string if null_string is not None else '')
                continue
            
            s_val = str(val)
            if trim: s_val = s_val.strip()
            
            should_quote = False
            if quote_mode == 'ALL':
                should_quote = True
            elif quote_mode == 'MINIMAL':
                if delimiter in s_val or (quote and quote in s_val) or '\n' in s_val or '\r' in s_val:
                    should_quote = True
            
            if should_quote:
                if escape:
                    s_val = s_val.replace(escape, escape + escape)
                if quote:
                    s_val = s_val.replace(quote, escape + quote if escape else quote + quote)
                s_val = quote + s_val + quote
            elif escape:
                 s_val = s_val.replace(delimiter, escape + delimiter)
                 
            row.append(s_val)
        output.append(delimiter.join(row))
        
    return record_separator.join(output) + (record_separator if records else '')