import io

class CSVParseError(Exception): pass
class IllegalArgumentException(Exception): pass

class ParserState:
    def __init__(self, text, config):
        self.text = text
        self.pos = 0
        self.length = len(text)
        self.delimiter = config.get('delimiter', ',')
        self.quote_char = config.get('quote', '"')
        self.escape_char = config.get('escape', None)
        self.ignore_empty_lines = config.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
        self.trim = config.get('trim', False)
        self.null_string = config.get('null_string', None)

    def peek(self, n=0):
        if self.pos + n >= self.length:
            return None
        return self.text[self.pos + n]

    def consume(self):
        char = self.peek()
        if char is not None:
            self.pos += 1
        return char

def parse_csv(text, config):
    state = ParserState(text, config)
    records = []
    current_record = []
    current_field = []
    in_quotes = False
    just_finished_field = False
    
    i = 0
    while i < state.length:
        char = text[i]
        
        if in_quotes:
            if char == state.quote_char:
                if i + 1 < state.length and text[i+1] == state.quote_char:
                    current_field.append(state.quote_char)
                    i += 1
                else:
                    in_quotes = False
            else:
                current_field.append(char)
        else:
            if char == state.quote_char:
                if not current_field and not just_finished_field:
                    in_quotes = True
                else:
                    raise CSVParseError("Malformed CSV: Unexpected quote")
            elif char == state.delimiter:
                field_val = "".join(current_field)
                if state.trim:
                    field_val = field_val.strip()
                if state.null_string is not None and field_val == state.null_string:
                    current_record.append(None)
                else:
                    current_record.append(field_val)
                current_field = []
                just_finished_field = True
            elif char in ('\r', '\n'):
                field_val = "".join(current_field)
                if state.trim:
                    field_val = field_val.strip()
                if state.null_string is not None and field_val == state.null_string:
                    current_record.append(None)
                else:
                    current_record.append(field_val)
                
                if not (state.ignore_empty_lines and not current_record and not any(current_record)):
                    records.append(current_record)
                
                current_record = []
                current_field = []
                just_finished_field = False
                if char == '\r' and i + 1 < state.length and text[i+1] == '\n':
                    i += 1
            else:
                current_field.append(char)
        i += 1

    if current_field or (current_record and not just_finished_field) or (not records and current_record):
        field_val = "".join(current_field)
        if state.trim:
            field_val = field_val.strip()
        if state.null_string is not None and field_val == state.null_string:
            current_record.append(None)
        else:
            current_record.append(field_val)
        records.append(current_record)

    if state.ignore_empty_lines:
        return [r for r in records if not (len(r) == 1 and r[0] == "")]
    return records

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote_char = config.get('quote', '"')
    record_separator = config.get('record_separator', '\r\n')
    null_string = config.get('null_string', None)
    
    output = []
    for record in records:
        row = []
        for val in record:
            if val is None:
                row.append(null_string if null_string is not None else "")
            else:
                s = str(val)
                if delimiter in s or quote_char in s or '\n' in s or '\r' in s:
                    s = s.replace(quote_char, quote_char + quote_char)
                    s = quote_char + s + quote_char
                row.append(s)
        output.append(delimiter.join(row))
    
    return record_separator.join(output) + (record_separator if output else "")