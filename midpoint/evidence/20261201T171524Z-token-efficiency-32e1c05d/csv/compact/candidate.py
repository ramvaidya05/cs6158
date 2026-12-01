import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVFormat:
    def __init__(self, delimiter=',', quote='"', escape=None, record_separator='\r\n', null_string=None, quote_mode='MINIMAL', ignore_empty_lines=True, ignore_surrounding_spaces=False, trim=False):
        self.delimiter = delimiter
        self.quote = quote
        self.escape = escape
        self.record_separator = record_separator
        self.null_string = null_string
        self.quote_mode = quote_mode
        self.ignore_empty_lines = ignore_empty_lines
        self.ignore_surrounding_spaces = ignore_surrounding_spaces
        self.trim = trim

def parse_csv(text, config):
    fmt = CSVFormat(**config)
    result = []
    current_record = []
    current_field = []
    in_quotes = False
    i = 0
    n = len(text)
    
    def is_delimiter(idx):
        return text.startswith(fmt.delimiter, idx)

    while i < n:
        char = text[i]
        if in_quotes:
            if fmt.quote and char == fmt.quote:
                if i + 1 < n and text[i+1] == fmt.quote:
                    current_field.append(fmt.quote)
                    i += 1
                else:
                    in_quotes = False
            elif fmt.escape and char == fmt.escape:
                if i + 1 < n:
                    i += 1
                    current_field.append(text[i])
            else:
                current_field.append(char)
        else:
            if fmt.quote and char == fmt.quote:
                in_quotes = True
            elif is_delimiter(i):
                current_record.append("".join(current_field))
                current_field = []
                i += len(fmt.delimiter) - 1
            elif char in ('\r', '\n'):
                current_record.append("".join(current_field))
                result.append(current_record)
                current_record = []
                current_field = []
                if char == '\r' and i + 1 < n and text[i+1] == '\n':
                    i += 1
            else:
                current_field.append(char)
        i += 1
    
    if current_field or current_record:
        current_record.append("".join(current_field))
        result.append(current_record)

    processed = []
    for rec in result:
        processed.append([None if x == fmt.null_string else x for x in rec])
    return processed

def print_csv(records, config):
    fmt = CSVFormat(**config)
    out = io.StringIO()
    for i, record in enumerate(records):
        line = []
        for field in record:
            if field is None:
                line.append(fmt.null_string if fmt.null_string is not None else "")
            else:
                val = str(field)
                if fmt.quote and (fmt.quote_mode == 'ALL' or any(c in val for c in [fmt.delimiter, fmt.quote, '\r', '\n'])):
                    val = val.replace(fmt.quote, fmt.quote + fmt.quote)
                    val = fmt.quote + val + fmt.quote
                line.append(val)
        out.write(fmt.delimiter.join(line))
        if i < len(records) - 1:
            out.write(fmt.record_separator)
    return out.getvalue()