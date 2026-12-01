import io
import csv

def _get_dialect_and_lterm(preset, config):
    preset_name = str(preset).upper()
    cfg = config or {}
    
    delimiter = ','
    quoting = csv.QUOTE_MINIMAL
    quotechar = cfg.get('quote', '"')
    escapechar = cfg.get('escape', None)
    skipinitialspace = False
    
    if 'quote' in cfg and cfg['quote'] is None:
        quotechar = None
        quoting = csv.QUOTE_NONE
        
    if preset_name == 'EXCEL':
        lineterminator = '\r\n'
    else:
        lineterminator = '\r\n'
        
    if quotechar is None and escapechar is None:
        quoting = csv.QUOTE_NONE
        
    class CustomDialect(csv.Dialect):
        delimiter = delimiter
        quotechar = quotechar if quotechar is not None else '"'
        escapechar = escapechar
        doublequote = True if escapechar is None else False
        skipinitialspace = skipinitialspace
        lineterminator = lineterminator
        quoting = quoting
        
    return CustomDialect, lineterminator

def parse(text, preset, config):
    dialect, _ = _get_dialect_and_lterm(preset, config)
    reader = csv.reader(io.StringIO(text), dialect=dialect)
    return [list(row) for row in reader]

def print_record(fields, preset, config):
    dialect, lineterminator = _get_dialect_and_lterm(preset, config)
    out = io.StringIO()
    writer = csv.writer(out, dialect=dialect, lineterminator=lineterminator)
    writer.writerow(fields)
    return out.getvalue()
