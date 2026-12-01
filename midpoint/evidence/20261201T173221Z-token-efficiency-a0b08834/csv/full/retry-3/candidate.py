import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def parse_csv(text, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
    ignore_empty_lines = config.get('ignore_empty_lines', True)
    null_string = config.get('null_string', None)
    trim = config.get('trim', False)

    if delimiter in ['\r', '\n']:
        raise IllegalArgumentException("The delimiter cannot be a line break")

    records = []
    current_record = []
    current_field = []
    i = 0
    n = len(text)

    def is_line_break(c):
        return c in ('\r', '\n')

    record_has_content = False
    in_quotes = False
    
    while i < n:
        c = text[i]
        
        if in_quotes:
            if c == quote:
                if i + 1 < n and text[i+1] == quote:
                    current_field.append(quote)
                    i += 1
                else:
                    in_quotes = False
            elif escape and c == escape:
                if i + 1 < n:
                    i += 1
                    current_field.append(text[i])
                else:
                    raise CSVParseError("EOF reached before encapsulated token finished")
            else:
                current_field.append(c)
        else:
            if c == quote:
                if current_field and not all(x.isspace() for x in current_field):
                    raise CSVParseError("invalid char between token and delimiter")
                in_quotes = True
            elif escape and c == escape:
                if i + 1 < n:
                    i += 1
                    current_field.append(text[i])
                else:
                    raise CSVParseError("invalid escape sequence")
            elif c == delimiter:
                val = "".join(current_field)
                if not ignore_surrounding_spaces:
                    pass
                else:
                    val = val.strip()
                if trim:
                    val = val.strip()
                if null_string is not None and val == null_string:
                    val = None
                current_record.append(val)
                current_field = []
                record_has_content = True
            elif is_line_break(c):
                if c == '\r' and i + 1 < n and text[i+1] == '\n':
                    i += 1
                val = "".join(current_field)
                if not ignore_surrounding_spaces:
                    pass
                else:
                    val = val.strip()
                if trim:
                    val = val.strip()
                if null_string is not None and val == null_string:
                    val = None
                current_record.append(val)
                if not ignore_empty_lines or record_has_content or current_record != [None] and any(x is not None for x in current_record) or (len(current_record) > 0 and current_record[0] != ''): 
                   records.append(current_record)
                current_record = []
                current_field = []
                record_has_content = False
            else:
                current_field.append(c)
        i += 1

    if in_quotes:
        raise CSVParseError("EOF reached before encapsulated token finished")

    if current_field or current_record:
        val = "".join(current_field)
        if not ignore_surrounding_spaces:
            pass
        else:
            val = val.strip()
        if trim:
            val = val.strip()
        if null_string is not None and val == null_string:
            val = None
        current_record.append(val)
        records.append(current_record)

    return records

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    record_separator = config.get('record_separator', '\r\n')
    quote_mode = config.get('quote_mode', 'MINIMAL')
    null_string = config.get('null_string', None)

    output = []
    for record in records:
        formatted_fields = []
        for i, field in enumerate(record):
            if field is None:
                if null_string is None:
                    str_field = ""
                else:
                    str_field = null_string
            else:
                str_field = str(field)
            
            should_quote = False
            if quote_mode == 'ALL':
                should_quote = True
            elif quote_mode == 'MINIMAL':
                if (delimiter in str_field or (quote and quote in str_field) or '\n' in str_field or '\r' in str_field or (i == 0 and str_field == '')):
                    should_quote = True
            
            if should_quote and quote:
                str_field = quote + str_field.replace(quote, quote + quote) + quote
            
            formatted_fields.append(str_field)
        output.append(delimiter.join(formatted_fields))
    
    return record_separator.join(output) + record_separator
