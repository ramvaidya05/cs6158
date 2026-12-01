import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class Parser:
    def __init__(self, text, config):
        self.text = text
        self.delimiter = config.get('delimiter', ',')
        self.quote = config.get('quote', '"')
        self.escape = config.get('escape', None)
        self.null_string = config.get('null_string', None)
        self.ignore_empty_lines = config.get('ignore_empty_lines', True)
        self.ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
        self.trim = config.get('trim', False)
        self.pos = 0
        self.length = len(text)
        self.records = []

    def parse(self):
        while self.pos < self.length:
            record = self._parse_record()
            if record is not None:
                self.records.append(record)
        return self.records

    def _parse_record(self):
        if self.pos >= self.length:
            return None
        
        fields = []
        in_quote = False
        field = []
        
        start_pos = self.pos
        while self.pos < self.length:
            char = self.text[self.pos]
            next_char = self.text[self.pos + 1] if self.pos + 1 < self.length else None

            if in_quote:
                if char == self.escape and next_char is not None:
                    field.append(next_char)
                    self.pos += 2
                    continue
                elif char == self.quote:
                    if next_char == self.quote:
                        field.append(self.quote)
                        self.pos += 2
                        continue
                    else:
                        in_quote = False
                        self.pos += 1
                        continue
                else:
                    field.append(char)
                    self.pos += 1
            else:
                if char == self.quote:
                    if field or (self.pos > start_pos and self.text[self.pos-1] != self.delimiter): 
                        raise CSVParseError("Malformed CSV")
                    in_quote = True
                    self.pos += 1
                elif char == self.delimiter:
                    fields.append(self._process_field("".join(field)))
                    field = []
                    self.pos += 1
                elif char in ('\r', '\n'):
                    fields.append(self._process_field("".join(field)))
                    if char == '\r' and next_char == '\n':
                        self.pos += 2
                    else:
                        self.pos += 1
                    return fields
                else:
                    field.append(char)
                    self.pos += 1

        if in_quote:
             raise CSVParseError("Unterminated quote")
        fields.append(self._process_field("".join(field)))
        return fields

    def _process_field(self, field):
        if self.ignore_surrounding_spaces:
            field = field.strip()
        if self.null_string is not None and field == self.null_string:
            return None
        return field

def parse_csv(text, config):
    if not text:
        return []
    parser = Parser(text, config)
    return parser.parse()

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    null_string = config.get('null_string', '')
    record_separator = config.get('record_separator', '\r\n')
    
    output = []
    for record in records:
        row = []
        for field in record:
            if field is None:
                val = null_string if null_string is not None else ""
            else:
                val = str(field)
            
            if delimiter in val or quote in val or '\n' in val or '\r' in val:
                val = quote + val.replace(quote, quote + quote) + quote
            row.append(val)
        output.append(delimiter.join(row))
    return record_separator.join(output) + (record_separator if records else "")