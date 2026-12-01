class CSVParseError(Exception):
    """Raised when CSV parsing fails due to syntax or IO errors."""
    pass

class IllegalArgumentException(Exception):
    """Raised when an invalid CSV configuration argument is provided."""
    pass

DISABLED = '\ufffe'

def _is_trim_char(c):
    return ord(c) <= 0x20

def _trim_string(s):
    if not s:
        return s
    start = 0
    end = len(s)
    while start < end and ord(s[start]) <= 0x20:
        start += 1
    while end > start and ord(s[end - 1]) <= 0x20:
        end -= 1
    return s[start:end]

def _validate_utf16_char(val, param_name):
    if val is None:
        return None
    if not isinstance(val, str):
        raise IllegalArgumentException(f"{param_name} must be a string or None")
    encoded = val.encode('utf-16-be')
    if len(encoded) != 2:
        raise IllegalArgumentException(f"{param_name} must be exactly one UTF-16 code unit")
    return val

def _validate_bool(val, param_name):
    if not isinstance(val, bool):
        raise IllegalArgumentException(f"{param_name} must be a boolean")
    return val

class FormatConfig:
    def __init__(self, config):
        if not isinstance(config, dict):
            raise IllegalArgumentException("Config must be a dictionary")
        
        # Delimiter
        delim = config.get("delimiter", ",")
        if not isinstance(delim, str):
            raise IllegalArgumentException("delimiter must be a string")
        if delim.encode('utf-16-be').__len__() != 2:
            raise IllegalArgumentException("delimiter must be exactly one UTF-16 code unit")
        if "\r" in delim or "\n" in delim:
            raise IllegalArgumentException("The delimiter cannot be a line break")
        if len(delim) == 0:
            raise IllegalArgumentException("The delimiter cannot be empty")
        self.delimiter = delim
        
        # Quote
        q = config.get("quote", '"')
        if q is not None:
            _validate_utf16_char(q, "quote")
            if "\r" in q or "\n" in q:
                raise IllegalArgumentException("The quoteChar cannot be a line break")
        self.quote = q
        
        # Escape
        esc = config.get("escape", None)
        if esc is not None:
            _validate_utf16_char(esc, "escape")
            if "\r" in esc or "\n" in esc:
                raise IllegalArgumentException("The escape character cannot be a line break")
        self.escape = esc
        
        # Record Separator
        rec_sep = config.get("record_separator", "\r\n")
        if rec_sep is not None and not isinstance(rec_sep, str):
            raise IllegalArgumentException("record_separator must be a string or None")
        self.record_separator = rec_sep
        
        # Null String
        null_str = config.get("null_string", None)
        if null_str is not None and not isinstance(null_str, str):
            raise IllegalArgumentException("null_string must be a string or None")
        self.null_string = null_str
        
        # Quote Mode
        qm = config.get("quote_mode", None)
        if qm is not None and qm not in ("ALL", "ALL_NON_NULL", "MINIMAL", "NON_NUMERIC", "NONE"):
            raise IllegalArgumentException(f"Invalid quote_mode: {qm}")
        self.quote_mode = qm
        
        # Booleans
        self.ignore_empty_lines = _validate_bool(config.get("ignore_empty_lines", False), "ignore_empty_lines")
        self.ignore_surrounding_spaces = _validate_bool(config.get("ignore_surrounding_spaces", False), "ignore_surrounding_spaces")
        self.trim = _validate_bool(config.get("trim", False), "trim")
        
        # Validations
        if self.quote is not None and self.delimiter == self.quote:
            raise IllegalArgumentException("The quoteChar character and the delimiter cannot be the same")
        if self.escape is not None and self.delimiter == self.escape:
            raise IllegalArgumentException("The escape character and the delimiter cannot be the same")
        if self.escape is None and self.quote_mode == "NONE":
            raise IllegalArgumentException("No quotes mode set but no escape character is set")

class ExtendedBufferedReader:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.length = len(text)
        self.last_char = -2 # UNDEFINED
        self.eol_counter = 0
        self.closed = False

    def read0(self):
        if self.pos >= self.length:
            current = -1
        else:
            current = ord(self.text[self.pos])
            self.pos += 1
        
        if (current == 13 or 
            (current == 10 and self.last_char != 13) or 
            (current == -1 and self.last_char not in (13, 10, -1))):
            self.eol_counter += 1
            
        self.last_char = current
        return current

    def look_ahead0(self):
        if self.pos >= self.length:
            return -1
        return ord(self.text[self.pos])

    def look_ahead_buf(self, buf_len):
        res = []
        for i in range(buf_len):
            idx = self.pos + i
            if idx < self.length:
                res.append(self.text[idx])
            else:
                break
        return res

    def read_buf(self, count):
        res = []
        for _ in range(count):
            c = self.read0()
            if c == -1:
                break
            res.append(chr(c))
        return res

    def read_line(self):
        if self.look_ahead0() == -1:
            return None
        buf = []
        while True:
            current = self.read0()
            if current == 13:
                if self.look_ahead0() == 10:
                    self.read0()
            if current == -1 or current == 10 or current == 13:
                break
            buf.append(chr(current))
        return "".join(buf)

class Lexer:
    def __init__(self, format_cfg, reader):
        self.reader = reader
        self.delimiter = format_cfg.delimiter
        self.escape = format_cfg.escape if format_cfg.escape is not None else DISABLED
        self.quote_char = format_cfg.quote if format_cfg.quote is not None else DISABLED
        self.comment_start = DISABLED
        self.ignore_surrounding_spaces = format_cfg.ignore_surrounding_spaces
        self.ignore_empty_lines = format_cfg.ignore_empty_lines
        self.first_eol = None
        self.is_last_token_delimiter = False

    def is_delimiter(self, ch):
        self.is_last_token_delimiter = False
        if ch == -1 or chr(ch) != self.delimiter[0]:
            return False
        if len(self.delimiter) == 1:
            self.is_last_token_delimiter = True
            return True
        
        delim_buf = self.reader.look_ahead_buf(len(self.delimiter) - 1)
        for i in range(len(delim_buf)):
            if delim_buf[i] != self.delimiter[i + 1]:
                return False
        read_res = self.reader.read_buf(len(self.delimiter) - 1)
        self.is_last_token_delimiter = (len(read_res) > 0)
        return self.is_last_token_delimiter

    def is_escape_delimiter(self):
        target_len = 2 * len(self.delimiter) - 1
        buf = self.reader.look_ahead_buf(target_len)
        if not buf or buf[0] != self.delimiter[0]:
            return False
        for i in range(1, len(self.delimiter)):
            if 2 * i >= len(buf) or 2 * i - 1 >= len(buf):
                return False
            if buf[2 * i] != self.delimiter[i] or buf[2 * i - 1] != self.escape:
                return False
        read_res = self.reader.read_buf(target_len)
        return len(read_res) > 0

    def is_start_of_line(self, ch):
        return ch == 10 or ch == 13 or ch == -2

    def is_end_of_file(self, ch):
        return ch == -1

    def is_quote_char(self, ch):
        return ch != -1 and chr(ch) == self.quote_char

    def is_escape(self, ch):
        return ch != -1 and chr(ch) == self.escape

    def read_end_of_line(self, ch):
        if ch == 13 and self.reader.look_ahead0() == 10:
            ch = self.reader.read0()
            if self.first_eol is None:
                self.first_eol = "\r\n"
        if self.first_eol is None:
            if ch == 10:
                self.first_eol = "\n"
            elif ch == 13:
                self.first_eol = "\r"
        return ch == 10 or ch == 13

    def read_escape(self):
        ch = self.reader.read0()
        if ch == ord('r'): return 13
        if ch == ord('n'): return 10
        if ch == ord('t'): return 9
        if ch == ord('b'): return 8
        if ch == ord('f'): return 12
        if ch in (13, 10, 12, 9, 8):
            return ch
        if ch == -1:
            raise CSVParseError("EOF whilst processing escape sequence")
        if chr(ch) in (self.escape, self.quote_char, self.comment_start):
            return ch
        return -1

    def next_token(self, token):
        last_char = self.reader.last_char
        c = self.reader.read0()
        eol = self.read_end_of_line(c)
        
        if self.ignore_empty_lines:
            while eol and self.is_start_of_line(last_char):
                last_char = c
                c = self.reader.read0()
                eol = self.read_end_of_line(c)
                if self.is_end_of_file(c):
                    token.type = "EOF"
                    return token
                    
        if self.is_end_of_file(last_char) or (not self.is_last_token_delimiter and self.is_end_of_file(c)):
            token.type = "EOF"
            return token
            
        while token.type == "INVALID":
            if self.ignore_surrounding_spaces:
                while c != -1 and chr(c).isspace() and not self.is_delimiter(c) and not eol:
                    c = self.reader.read0()
                    eol = self.read_end_of_line(c)
            if self.is_delimiter(c):
                token.type = "TOKEN"
            elif eol:
                token.type = "EORECORD"
            elif self.is_quote_char(c):
                self.parse_encapsulated_token(token)
            elif self.is_end_of_file(c):
                token.type = "EOF"
                token.is_ready = True
            else:
                self.parse_simple_token(token, c)
        return token

    def parse_encapsulated_token(self, token):
        token.is_quoted = True
        while True:
            c = self.reader.read0()
            if self.is_escape(c):
                if self.is_escape_delimiter():
                    token.content.extend(list(self.delimiter))
                else:
                    unescaped = self.read_escape()
                    if unescaped == -1:
                        token.content.append(chr(c))
                        token.content.append(chr(self.reader.last_char))
                    else:
                        token.content.append(chr(unescaped))
            elif self.is_quote_char(c):
                if self.is_quote_char(self.reader.look_ahead0()):
                    c = self.reader.read0()
                    token.content.append(chr(c))
                else:
                    while True:
                        c = self.reader.read0()
                        if self.is_delimiter(c):
                            token.type = "TOKEN"
                            return token
                        if self.is_end_of_file(c):
                            token.type = "EOF"
                            token.is_ready = True
                            return token
                        if self.read_end_of_line(c):
                            token.type = "EORECORD"
                            return token
                        if c == -1 or not chr(c).isspace():
                            raise CSVParseError("invalid char between encapsulated token and delimiter")
            elif self.is_end_of_file(c):
                raise CSVParseError("EOF reached before encapsulated token finished")
            else:
                token.content.append(chr(c))

    def parse_simple_token(self, token, ch):
        while True:
            if self.read_end_of_line(ch):
                token.type = "EORECORD"
                break
            if self.is_end_of_file(ch):
                token.type = "EOF"
                token.is_ready = True
                break
            if self.is_delimiter(ch):
                token.type = "TOKEN"
                break
            if self.is_escape(ch):
                if self.is_escape_delimiter():
                    token.content.extend(list(self.delimiter))
                else:
                    unescaped = self.read_escape()
                    if unescaped == -1:
                        token.content.append(chr(ch))
                        token.content.append(chr(self.reader.last_char))
                    else:
                        token.content.append(chr(unescaped))
            else:
                token.content.append(chr(ch))
            ch = self.reader.read0()
            
        if self.ignore_surrounding_spaces:
            while token.content and token.content[-1].isspace():
                token.content.pop()
        return token

class Token:
    def __init__(self):
        self.type = "INVALID"
        self.content = []
        self.is_ready = False
        self.is_quoted = False

    def reset(self):
        self.type = "INVALID"
        self.content.clear()
        self.is_ready = False
        self.is_quoted = False

def parse_csv(text, config):
    if text is None:
        raise IllegalArgumentException("Text cannot be None")
    format_cfg = FormatConfig(config)
    reader = ExtendedBufferedReader(text)
    lexer = Lexer(format_cfg, reader)
    
    records = []
    current_record = []
    reusable_token = Token()
    
    def handle_null(input_str, is_quoted):
        null_str = format_cfg.null_string
        strict = format_cfg.quote_mode in ("ALL_NON_NULL", "NON_NUMERIC")
        if input_str == null_str:
            return input_str if (strict and is_quoted) else None
        return None if (strict and null_str is None and input_str == "" and not is_quoted) else input_str

    def add_record_value(last_record):
        raw_str = "".join(reusable_token.content)
        if format_cfg.trim:
            raw_str = _trim_string(raw_str)
        current_record.append(handle_null(raw_str, reusable_token.is_quoted))

    while True:
        reusable_token.reset()
        lexer.next_token(reusable_token)
        
        if reusable_token.type == "TOKEN":
            add_record_value(False)
        elif reusable_token.type == "EORECORD":
            add_record_value(True)
            records.append(current_record)
            current_record = []
        elif reusable_token.type == "EOF":
            if reusable_token.is_ready:
                add_record_value(True)
                records.append(current_record)
                current_record = []
            break
        else:
            raise CSVParseError("Invalid token type")
            
    return records

def _print_with_escapes(value, out, format_cfg):
    delim = format_cfg.delimiter
    escape = format_cfg.escape
    pos = 0
    end = len(value)
    while pos < end:
        c = value[pos]
        is_delim = value.startswith(delim, pos)
        if c in ('\r', '\n') or c == escape or is_delim:
            if c == '\n':
                c = 'n'
            elif c == '\r':
                c = 'r'
            out.append(escape)
            out.append(c)
            if is_delim:
                for i in range(1, len(delim)):
                    pos += 1
                    out.append(escape)
                    out.append(value[pos])
        else:
            out.append(c)
        pos += 1

def _print_with_quotes(object_val, value, out, new_record, format_cfg):
    quote = False
    len_v = len(value)
    delim = format_cfg.delimiter
    quote_char = format_cfg.quote
    escape_char = format_cfg.escape if format_cfg.escape is not None else quote_char
    quote_mode = format_cfg.quote_mode or "MINIMAL"
    
    if quote_mode in ("ALL", "ALL_NON_NULL"):
        quote = True
    elif quote_mode == "NON_NUMERIC":
        quote = True  # Strings are non-numeric
    elif quote_mode == "NONE":
        _print_with_escapes(value, out, format_cfg)
        return
    elif quote_mode == "MINIMAL":
        if len_v <= 0:
            if new_record:
                quote = True
        else:
            c = value[0]
            if ord(c) <= ord('#'):
                quote = True
            else:
                pos = 0
                while pos < len_v:
                    c = value[pos]
                    if c in ('\n', '\r') or c == quote_char or c == escape_char or value.startswith(delim, pos):
                        quote = True
                        break
                    pos += 1
                if not quote:
                    if _is_trim_char(value[-1]):
                        quote = True
        if not quote:
            out.append(value)
            return
            
    if not quote:
        out.append(value)
        return
        
    out.append(quote_char)
    pos = 0
    start = 0
    while pos < len_v:
        c = value[pos]
        if c == quote_char or c == escape_char:
            out.append(value[start:pos])
            out.append(escape_char)
            start = pos
        pos += 1
    out.append(value[start:pos])
    out.append(quote_char)

def print_csv(records, config):
    format_cfg = FormatConfig(config)
    out = []
    
    for record in records:
        new_record = True
        for val in record:
            if not new_record:
                out.append(format_cfg.delimiter)
                
            if val is None:
                if format_cfg.null_string is None:
                    char_seq = ""
                elif format_cfg.quote_mode == "ALL":
                    char_seq = f"{format_cfg.quote}{format_cfg.null_string}{format_cfg.quote}"
                else:
                    char_seq = format_cfg.null_string
            else:
                char_seq = str(val)
                
            if format_cfg.trim:
                char_seq = _trim_string(char_seq)
                
            if val is None:
                out.append(char_seq)
            elif format_cfg.quote is not None:
                _print_with_quotes(val, char_seq, out, new_record, format_cfg)
            elif format_cfg.escape is not None:
                _print_with_escapes(char_seq, out, format_cfg)
            else:
                out.append(char_seq)
                
            new_record = False
            
        if format_cfg.record_separator is not None:
            out.append(format_cfg.record_separator)
            
    return "".join(out)
