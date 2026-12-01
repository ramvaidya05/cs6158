import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def parse_csv(text, config):
    delimiter = config.get('delimiter', ',')
    quotechar = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_empty_lines = config.get('ignore_empty_lines', True)
    ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
    trim = config.get('trim', False)
    null_string = config.get('null_string', None)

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
        elif quotechar is not None and char == quotechar:
            in_quotes = not in_quotes
        elif not in_quotes and escape is not None and char == escape:
            escaped = True
        elif not in_quotes and char == delimiter:
            val = ''.join(current_field)
            if ignore_surrounding_spaces: val = val.strip()
            if trim: val = val.strip()
            if null_string is not None and val == null_string: val = None
            current_record.append(val)
            current_field = []
        elif not in_quotes and (char == '\n' or char == '\r'):
            if char == '\r' and i + 1 < len(text) and text[i+1] == '\n':
                i += 1
            val = ''.join(current_field)
            if ignore_surrounding_spaces: val = val.strip()
            if trim: val = val.strip()
            if null_string is not None and val == null_string: val = None
            current_record.append(val)
            
            if not (ignore_empty_lines and len(current_record) == 1 and current_record[0] is None or current_record[0] == ''): 
                records.append(current_record)
            elif not ignore_empty_lines:
                records.append(current_record)
            
            current_record = []
            current_field = []
        else:
            current_field.append(char)
        i += 1
    
    if current_field or current_record:
        val = ''.join(current_field)
        if ignore_surrounding_spaces: val = val.strip()
        if trim: val = val.strip()
        if null_string is not None and val == null_string: val = None
        current_record.append(val)
        records.append(current_record)
        
    return records

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quotechar = config.get('quote', '"')
    escape = config.get('escape', None)
    record_separator = config.get('record_separator', '\r\n')
    null_string = config.get('null_string', '')
    
    output = []
    for record in records:
        row_strs = []
        for field in record:
            if field is None:
                row_strs.append(str(null_string))
            else:
                f = str(field)
                if delimiter in f or (quotechar and quotechar in f) or (escape and escape in f):
                    f = f.replace(quotechar, escape + quotechar) if escape else f.replace(quotechar, quotechar + quotechar)
                    f = quotechar + f + quotechar
                row_strs.append(f)
        output.append(delimiter.join(row_strs))
    return record_separator.join(output) + record_separator