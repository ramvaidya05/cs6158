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
        self.trailing_delimiter = kwargs.get('trailing_delimiter', False)
        self._validate()

    def _validate(self):
        if not self.delimiter or len(self.delimiter) != 1:
            raise IllegalArgumentException("Delimiter must be a single character")
        if self.quote and len(self.quote) != 1:
            raise IllegalArgumentException("Quote must be a single character")
        if self.escape and len(self.escape) != 1:
            raise IllegalArgumentException("Escape must be a single character")
        if self.quote and self.quote == self.delimiter:
            raise IllegalArgumentException("Quote and delimiter cannot be the same")

def parse_csv(text, config):
    fmt = CSVFormat(**config)
    records = []
    curr_record = []
    field_buf = []
    in_quotes = False
    escaped = False
    
    # State machine setup
    i = 0
    n = len(text)
    
    def add_field(val):
        if fmt.ignore_surrounding_spaces:
            val = val.strip()
        if fmt.trim:
            val = val.strip()
        if fmt.null_string is not None and val == fmt.null_string:
            curr_record.append(None)
        else:
            curr_record.append(val)

    def push_record():
        if fmt.ignore_empty_lines and len(curr_record) == 1 and curr_record[0] == "":
            return
        records.append(list(curr_record))
        curr_record.clear()

    while i < n:
        c = text[i]
        if escaped:
            field_buf.append(c)
            escaped = False
        elif fmt.escape and c == fmt.escape:
            if i + 1 < n:
                escaped = True
            else:
                raise CSVParseError("EOF whilst processing escape sequence")
        elif fmt.quote and c == fmt.quote:
            if in_quotes and i + 1 < n and text[i+1] == fmt.quote:
                field_buf.append(fmt.quote)
                i += 1
            else:
                in_quotes = not in_quotes
        elif not in_quotes and c == fmt.delimiter:
            add_field("".join(field_buf))
            field_buf = []
        elif not in_quotes and (c == '\n' or c == '\r'):
            add_field("".join(field_buf))
            field_buf = []
            push_record()
            if c == '\r' and i + 1 < n and text[i+1] == '\n':
                i += 1
        else:
            field_buf.append(c)
        i += 1

    if in_quotes:
        raise CSVParseError("EOF reached before encapsulated token finished")

    if field_buf or curr_record:
        add_field("".join(field_buf))
        push_record()

    return records

def print_csv(records, config):
    fmt = CSVFormat(**config)
    output = []
    for record in records:
        row = []
        for val in record:
            if val is None:
                s = fmt.null_string if fmt.null_string is not None else ""
            else:
                s = str(val)
            
            must_quote = (fmt.quote_mode == 'ALL') or \
                         (fmt.delimiter in s) or \
                         (fmt.quote and fmt.quote in s) or \
                         ('\n' in s or '\r' in s)
            
            if must_quote:
                s = s.replace(fmt.quote, fmt.quote + fmt.quote)
                s = fmt.quote + s + fmt.quote
            row.append(s)
        output.append(fmt.delimiter.join(row))
    return fmt.record_separator.join(output) + fmt.record_separator