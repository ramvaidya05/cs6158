import csv
import io
import sys

class CSVParseError(Exception):
    pass

class IllegalArgumentException(Exception):
    pass

def _get_dialect(config):
    # Mapping Commons CSV config to Python csv module params
    # Note: Python's csv module is somewhat limited in custom flexibility compared to Java's byte-level lexer.
    # We map common configurations best-effort.
    dialect = csv.excel
    if config.get('delimiter'):
        dialect.delimiter = config['delimiter']
    if config.get('quote'):
        dialect.quotechar = config['quote']
    if config.get('escape'):
        dialect.escapechar = config['escape']
    if config.get('record_separator'):
        dialect.lineterminator = config['record_separator']
    
    # Quote Modes
    q_mode = config.get('quote_mode')
    if q_mode == 'ALL' or q_mode == 'ALL_NON_NULL':
        dialect.quoting = csv.QUOTE_ALL
    elif q_mode == 'MINIMAL':
        dialect.quoting = csv.QUOTE_MINIMAL
    elif q_mode == 'NONE':
        dialect.quoting = csv.QUOTE_NONE
    elif q_mode == 'NON_NUMERIC':
        dialect.quoting = csv.QUOTE_NONNUMERIC
    
    return dialect

def parse_csv(text, config):
    try:
        dialect = _get_dialect(config)
        # Handle trim/ignore_surrounding_spaces manually as csv module doesn't handle them implicitly
        trim = config.get('trim', False)
        
        reader = csv.reader(io.StringIO(text), dialect=dialect)
        records = []
        for row in reader:
            if config.get('ignore_empty_lines') and not any(row):
                continue
            
            clean_row = []
            null_string = config.get('null_string')
            for field in row:
                f = field.strip() if trim else field
                if null_string is not None and f == null_string:
                    clean_row.append(None)
                else:
                    clean_row.append(f)
            records.append(clean_row)
        return records
    except Exception as e:
        raise CSVParseError(str(e))

def print_csv(records, config):
    try:
        output = io.StringIO()
        dialect = _get_dialect(config)
        writer = csv.writer(output, dialect=dialect)
        
        null_string = config.get('null_string', '')
        
        for row in records:
            processed_row = []
            for item in row:
                if item is None:
                    processed_row.append(null_string)
                else:
                    processed_row.append(str(item))
            writer.writerow(processed_row)
            
        return output.getvalue()
    except Exception as e:
        raise IllegalArgumentException(str(e))