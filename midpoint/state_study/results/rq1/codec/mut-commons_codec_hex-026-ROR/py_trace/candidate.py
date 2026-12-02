DIGITS_LOWER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f']
DIGITS_UPPER = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

class DecoderException(Exception):
    pass

def toAlphabet(toLowerCase):
    return DIGITS_LOWER if toLowerCase else DIGITS_UPPER

def toDigit(ch, index):
    digit = int(ch, 16) if ch in '0123456789abcdefABCDEF\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19\uff41\uff42\uff43\uff44\uff45\uff46\uff21\uff22\uff23\uff24\uff25\uff26' else -1
    if ch == '\uff10': digit = 0
    elif ch == '\uff11': digit = 1
    elif ch == '\uff12': digit = 2
    elif ch == '\uff13': digit = 3
    elif ch == '\uff14': digit = 4
    elif ch == '\uff15': digit = 5
    elif ch == '\uff16': digit = 6
    elif ch == '\uff17': digit = 7
    elif ch == '\uff18': digit = 8
    elif ch == '\uff19': digit = 9
    elif ch in ('\uff41', '\uff21'): digit = 10
    elif ch in ('\uff42', '\uff22'): digit = 11
    elif ch in ('\uff43', '\uff23'): digit = 12
    elif ch in ('\uff44', '\uff24'): digit = 13
    elif ch in ('\uff45', '\uff25'): digit = 14
    elif ch in ('\uff46', '\uff26'): digit = 15
    
    try:
        if len(ch) == 1 and ch not in '\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19\uff41\uff42\uff43\uff44\uff45\uff46\uff21\uff22\uff23\uff24\uff25\uff26':
            digit = int(ch, 16)
    except ValueError:
        digit = -1
        
    if digit == -1:
        raise DecoderException(f'Illegal hexadecimal character 0x{ord(ch) & 0xFF:02X} at index {index}.')
    return digit

def decodeHex(data, out=None, outOffset=0):
    if isinstance(data, str):
        data = list(data)
    len_data = len(data)
    if (len_data & 1) != 0:
        raise DecoderException(f'Odd number of characters {len_data}.')
    outLen = len_data >> 1
    if out is None:
        out = bytearray(outLen)
    if len(out) - outOffset < outLen:
        raise DecoderException('Output array is not large enough to accommodate decoded data.')
    for i in range(outOffset, outOffset + outLen):
        j = (i - outOffset) * 2
        f = toDigit(data[j], j) << 4
        j += 1
        f |= toDigit(data[j], j)
        out[i - outOffset] = f & 0xFF
    return list(out)

def encodeHex(data, toLowerCase=True):
    if isinstance(toLowerCase, bool):
        toDigits = toAlphabet(toLowerCase)
    else:
        toDigits = toLowerCase
    return encodeHex_full(data, 0, len(data), toDigits, [''] * (len(data) << 1), 0)

def encodeHex_full(data, dataOffset, dataLen, toDigits, out, outOffset):
    j = outOffset
    for i in range(dataOffset, dataOffset + dataLen):
        b = data[i] & 0xFF
        out[j] = toDigits[(0xF0 & b) >> 4]
        j += 1
        out[j] = toDigits[0x0F & b]
        j += 1
    return out

def encodeHexString(data, toLowerCase=True):
    if isinstance(toLowerCase, bool):
        return ''.join(encodeHex(data, toLowerCase))
    else:
        return ''.join(encodeHex(data, toLowerCase))

def run(operation, data, lower=True):
    if operation == 'encode':
        return encodeHexString(data, lower)
    elif operation == 'decode':
        try:
            return decodeHex(data)
        except DecoderException as e:
            raise ValueError(str(e))
    else:
        raise ValueError(f'Unsupported operation: {operation}')
