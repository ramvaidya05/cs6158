import io

class CSVParseError(Exception): pass
class IllegalArgumentException(Exception): pass

def parse_csv(text, config):
    delim = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_empty = config.get('ignore_empty_lines', True)
    ignore_surrounding = config.get('ignore_surrounding_spaces', False)
    trim = config.get('trim', False)
    null_str = config.get('null_string', None)
    
    if len(delim) != 1: raise IllegalArgumentException("Delimiter must be 1 char")
    
    records = []
    current_record = []
    field = []
    in_quotes = False
    escaped = False
    pos = 0
    length = len(text)
    
    def is_line_break(i):
        if i >= length: return False
        return text[i] == '\n' or text[i] == '\r'

    def handle_field():
        val = "".join(field)
        if trim:
            val = val.strip()
        field.clear()
        if null_str is not None and val == null_str:
            current_record.append(None)
        else:
            current_record.append(val)

    while pos < length:
        ch = text[pos]
        
        if escaped:
            field.append(ch)
            escaped = False
        elif ch == escape and escape is not None:
            escaped = True
        elif ch == quote and quote is not None:
            in_quotes = not in_quotes
        elif not in_quotes and ch == delim:
            handle_field()
        elif not in_quotes and (ch == '\r' or ch == '\n'):
            handle_field()
            records.append(list(current_record))
            current_record.clear()
            if ch == '\r' and pos + 1 < length and text[pos + 1] == '\n':
                pos += 1
        else:
            field.append(ch)
        pos += 1
    
    if field or current_record:
        handle_field()
        records.append(current_record)
        
    if ignore_empty and records:
        records = [r for r in records if not (len(r) == 1 and r[0] == "")]
        
    return records

def print_csv(records, config):
    delim = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    sep = config.get('record_separator', '\r\n')
    null_str = config.get('null_string', None)
    
    out = io.StringIO()
    for record in records:
        out_row = []
        for val in record:
            if val is None:
                out_row.append(null_str if null_str is not None else "")
            else:
                s = str(val)
                if quote is not None and (delim in s or quote in s or '\n' in s or '\r' in s):
                    s = s.replace(quote, quote + quote)
                    s = quote + s + quote
                out_row.append(s)
        out.write(delim.join(out_row) + sep)
    return out.getvalue()