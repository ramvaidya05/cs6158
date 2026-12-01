import io

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

class CSVParser:
    def __init__(self, text, config):
        self.text = text
        self.delimiter = config.get('delimiter', ',')
        self.quote = config.get('quote', '"')
        self.escape = config.get('escape', None)
        self.ignore_empty_lines = config.get('ignore_empty_lines', False)
        self.ignore_surrounding_spaces = config.get('ignore_surrounding_spaces', False)
        self.trim = config.get('trim', False)
        self.null_string = config.get('null_string', None)
        self.records = []
        self._parse()

    def _parse(self):
        lines = self._split_lines(self.text)
        for line in lines:
            if self.ignore_empty_lines and not line.strip():
                continue
            
            if not line.strip() and not self.ignore_empty_lines:
                self.records.append([])
                continue

            parts = self._split_fields(line)
            processed = []
            for part in parts:
                if self.ignore_surrounding_spaces or self.trim:
                    part = part.strip()
                if self.null_string is not None and part == self.null_string:
                    processed.append(None)
                else:
                    processed.append(part)
            self.records.append(processed)

    def _split_lines(self, text):
        return text.replace('\r\n', '\n').replace('\r', '\n').split('\n')

    def _split_fields(self, line):
        result = []
        current = []
        in_quotes = False
        i = 0
        while i < len(line):
            char = line[i]
            if self.quote and char == self.quote:
                in_quotes = not in_quotes
            elif self.escape and char == self.escape and i + 1 < len(line):
                current.append(line[i + 1])
                i += 1
            elif not in_quotes and line.startswith(self.delimiter, i):
                result.append("".join(current))
                current = []
                i += len(self.delimiter) - 1
            else:
                current.append(char)
            i += 1
        result.append("".join(current))
        return result

def parse_csv(text, config):
    try:
        parser = CSVParser(text, config)
        return parser.records
    except Exception as e:
        raise CSVParseError(str(e))

def print_csv(records, config):
    delimiter = config.get('delimiter', ',')
    quote = config.get('quote', '"')
    escape = config.get('escape', None)
    null_string = config.get('null_string', '')
    record_separator = config.get('record_separator', '\r\n')
    
    output = []
    for record in records:
        row = []
        for field in record:
            if field is None:
                row.append(null_string)
            else:
                val = str(field)
                if delimiter in val or quote in val:
                    val = f"{quote}{val.replace(quote, escape + quote if escape else quote + quote)}{quote}"
                row.append(val)
        output.append(delimiter.join(row))
    
    return record_separator.join(output) + record_separator