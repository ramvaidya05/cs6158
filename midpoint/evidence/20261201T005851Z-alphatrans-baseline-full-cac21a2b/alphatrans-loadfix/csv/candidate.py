from __future__ import annotations

def _alphatrans_import_stub(*args, **kwargs):
    raise RuntimeError("dynamic import is disabled by the harness dependency policy")

# ---- AlphaTrans module Constants ----
import re
import io
import typing
from typing import *


class Constants:

    US: str = '\x1f'
    UNDEFINED: int = -2
    TAB: str = '\t'
    SQL_NULL_STRING: str = "\\N"
    SP: str = ' '
    RS: str = chr(30)
    PIPE: str = '|'
    PARAGRAPH_SEPARATOR: str = "\u2029"
    NEXT_LINE: str = "\u0085"
    LINE_SEPARATOR: str = "\u2028"
    LF: str = '\n'
    FF: str = '\f'
    END_OF_STREAM: int = -1
    EMPTY_STRING_ARRAY: List[str] = []
    EMPTY: str = ""
    DOUBLE_QUOTE_CHAR: str = '"'
    CRLF: str = "\r\n"
    CR: str = '\r'
    COMMENT: str = '#'
    COMMA: str = ","
    BACKSPACE: str = '\b'
    BACKSLASH: str = '\\'
    def __init__(self) -> None:
        raise NotImplementedError("This class cannot be instantiated")

# ---- AlphaTrans module CSVRecord ----
import time
import re
import io
import numbers
import enum
import typing
from typing import *
import os


class CSVRecord():

    __parser: CSVParser = None

    __values: typing.List[typing.List[str]] = None

    __recordNumber: int = 0

    __comment: str = ''

    __characterPosition: int = 0

    __serialVersionUID: int = 1
    def toString(self) -> str:
        return f"CSVRecord [comment='{self.__comment}', recordNumber={self.__recordNumber}, values={self.__values}]"
    def iterator(self) -> typing.Iterator[str]:
        return iter(self.toList())
    def values(self) -> typing.List[typing.List[str]]:
        return self.__values
    def toMap(self) -> typing.Dict[str, str]:
        return self.putIn({})
    def toList(self) -> typing.List[str]:
        return list(self.stream())
    def stream(self) -> typing.Iterable[str]:
        return iter(self.__values)
    def size(self) -> int:
        return len(self.__values)
    def putIn(self, map_: typing.Any) -> typing.Any:
        header_map = self.__getHeaderMapRaw()
        if header_map is None:
            return map_
        
        for key, value in header_map.items():
            if value < len(self.__values[0]):
                map_[key] = self.__values[0][value]
        
        return map_
    def isSet1(self, name: str) -> bool:
        return self.isMapped(name) and self.__getHeaderMapRaw().get(name).intValue() < len(self.__values)
    def isSet0(self, index: int) -> bool:
        return 0 <= index < len(self.__values)
    def isMapped(self, name: str) -> bool:
        header_map = self.__getHeaderMapRaw()
        return header_map is not None and name in header_map
    def isConsistent(self) -> bool:
        header_map = self.__getHeaderMapRaw()
        return header_map is None or len(header_map) == len(self.__values)
    def hasComment(self) -> bool:
        return self.__comment is not None
    def getRecordNumber(self) -> int:
        return self.__recordNumber
    def getParser(self) -> CSVParser:
        return self.__parser
    def getComment(self) -> str:
        return self.__comment
    def getCharacterPosition(self) -> int:
        return self.__characterPosition
    def get2(self, name: str) -> str:
        header_map = self.__getHeaderMapRaw()
        if header_map is None:
            raise RuntimeError(
                "No header mapping was specified, the record values can't be accessed by name"
            )
        index = header_map.get(name)
        if index is None:
            raise ValueError(
                f"Mapping for {name} not found, expected one of {list(header_map.keys())}"
            )
        try:
            return self.__values[index]
        except IndexError:
            raise ValueError(
                f"Index for header '{name}' is {index} but CSVRecord only has {len(self.__values)} values!"
            )
    def get1(self, i: int) -> str:
        return self.__values[i]
    def get0(self, e: enum.Enum) -> str:
        return self.get2(None if e is None else e.name)
    def __getHeaderMapRaw(self) -> typing.Optional[typing.Dict[str, int]]:
        return None if self.__parser is None else self.__parser.getHeaderMapRaw()
    def __init__(self, parser: CSVParser, values: typing.List[str], comment: str, recordNumber: int, characterPosition: int) -> None:
        self.__recordNumber = recordNumber
        self.__values = values if values is not None else Constants.EMPTY_STRING_ARRAY
        self.__parser = parser
        self.__comment = comment
        self.__characterPosition = characterPosition

# ---- AlphaTrans module DuplicateHeaderMode ----
import re
import io


class DuplicateHeaderMode:

    DISALLOW: DuplicateHeaderMode = None

    ALLOW_EMPTY: DuplicateHeaderMode = None

    ALLOW_ALL: DuplicateHeaderMode = None


# ---- AlphaTrans module ExtendedBufferedReader ----
import re
from io import IOBase
import io
import numbers
import typing
from typing import *
import os


class ExtendedBufferedReader(io.BufferedReader):

    __closed: bool = False

    __position: int = 0

    __eolCounter: int = 0

    __lastChar: int = Constants.UNDEFINED
    def readLine(self) -> str:
        if self.lookAhead0() == Constants.END_OF_STREAM:
            return None
        buffer = []
        while True:
            current = self.read0()
            if current == ord(Constants.CR):
                next_char = self.lookAhead0()
                if next_char == ord(Constants.LF):
                    self.read0()
            if current in (Constants.END_OF_STREAM, ord(Constants.LF), ord(Constants.CR)):
                break
            buffer.append(chr(current))
        return ''.join(buffer)
    def close(self) -> None:
        self.__closed = True
        self.__lastChar = Constants.END_OF_STREAM
        super().close()
    def read1(self, buf: typing.List[str], offset: int, length: int) -> int:
        if length == 0:
            return 0

        len_read = super().readinto(memoryview(buf)[offset:offset + length])

        if len_read > 0:
            for i in range(offset, offset + len_read):
                ch = buf[i]
                if ch == Constants.LF:
                    if Constants.CR != (buf[i - 1] if i > offset else self.__lastChar):
                        self.__eolCounter += 1
                elif ch == Constants.CR:
                    self.__eolCounter += 1

            self.__lastChar = buf[offset + len_read - 1]

        elif len_read == Constants.END_OF_STREAM:
            self.__lastChar = Constants.END_OF_STREAM

        self.__position += len_read
        return len_read
    def read0(self) -> int:
        current = self.read(1)  # Read a single character
        if not current:  # If no character is read, end of stream
            current = Constants.END_OF_STREAM
        else:
            current = ord(current)  # Convert character to its ASCII value

        if (current == ord(Constants.CR) or
            (current == ord(Constants.LF) and self.__lastChar != ord(Constants.CR)) or
            (current == Constants.END_OF_STREAM and
             self.__lastChar != ord(Constants.CR) and
             self.__lastChar != ord(Constants.LF) and
             self.__lastChar != Constants.END_OF_STREAM)):
            self.__eolCounter += 1

        self.__lastChar = current
        self.__position += 1
        return self.__lastChar
    def isClosed(self) -> bool:
        return self.__closed
    def lookAhead2(self, n: int) -> typing.List[str]:
        buf = [''] * n  # Create a list of empty strings with size n
        return self.lookAhead1(buf)
    def lookAhead1(self, buf: typing.List[str]) -> typing.List[str]:
        n = len(buf)
        self.mark(n)
        self.readinto(buf)
        self.reset()
        return buf
    def lookAhead0(self) -> int:
        self.mark(1)
        c = self.read(1)
        self.reset()
        return ord(c) if c else -1
    def getPosition(self) -> int:
        return self.__position
    def getLastChar(self) -> int:
        return self.__lastChar
    def getCurrentLineNumber(self) -> int:
        if (self.__lastChar == Constants.CR or
            self.__lastChar == Constants.LF or
            self.__lastChar == Constants.UNDEFINED or
            self.__lastChar == Constants.END_OF_STREAM):
            return self.__eolCounter  # counter is accurate
        return self.__eolCounter + 1  # Allow for counter being incremented only at EOL

# ---- AlphaTrans module Token ----
import re
from io import StringIO
import io
import typing
from typing import *


class Token:

    content: io.StringIO = io.StringIO(" " * 50)
    __INITIAL_TOKEN_LENGTH: int = 50
    isQuoted: bool = False

    isReady: bool = False

    type: typing.Type = None


    @staticmethod
    def initialize_fields() -> None:
        type: typing.Type = Type.INVALID

    def toString(self) -> str:
        return f"{self.type.name()} [{self.content.getvalue()}]"
    def reset(self) -> None:
        self.content = io.StringIO(" " * 50)  # Reset content to an empty StringIO
        self.type = Type.INVALID
        self.isReady = False
        self.isQuoted = False
class Type:

    COMMENT: typing.Type = None

    EORECORD: typing.Type = None

    EOF: typing.Type = None

    TOKEN: typing.Type = None

    INVALID: typing.Type = None



Token.initialize_fields()
# ---- AlphaTrans module Lexer ----
import re
from io import StringIO
import io
import numbers
import typing
from typing import *
import os


class Lexer():

    __isLastTokenDelimiter: bool = False

    __firstEol: str = ''

    __reader: ExtendedBufferedReader = None

    __ignoreEmptyLines: bool = False

    __ignoreSurroundingSpaces: bool = False

    __commentStart: str = '\u0000'

    __quoteChar: str = '\u0000'

    __escape: str = '\u0000'

    __escapeDelimiterBuf: typing.List[str] = None

    __delimiterBuf: typing.List[str] = None

    __delimiter: typing.List[str] = None

    __DISABLED: str = '\ufffe'
    __LF_STRING: str = str(Constants.LF)
    __CR_STRING: str = Constants.CR
    def close(self) -> None:
        self.__reader.close()
    def __parseSimpleToken(self, token: Token, ch: int) -> Token:
        while True:
            if self.readEndOfLine(ch):
                token.type = Constants.EORECORD
                break
            if self.isEndOfFile(ch):
                token.type = Constants.EOF
                token.isReady = True  # There is data at EOF
                break
            if self.isDelimiter(ch):
                token.type = Constants.TOKEN
                break
            if self.isEscape(ch):
                if self.isEscapeDelimiter():
                    token.content.write(''.join(self.__delimiter))
                else:
                    unescaped = self.readEscape()
                    if unescaped == Constants.END_OF_STREAM:  # unexpected char after escape
                        token.content.write(chr(ch))
                        token.content.write(chr(self.__reader.getLastChar()))
                    else:
                        token.content.write(chr(unescaped))
            else:
                token.content.write(chr(ch))
            ch = self.__reader.read0()  # continue

        if self.__ignoreSurroundingSpaces:
            self.trimTrailingSpaces(token.content)

        return token
    def __parseEncapsulatedToken(self, token: Token) -> Token:
        token.isQuoted = True
        start_line_number = self.getCurrentLineNumber()
        while True:
            c = self.__reader.read0()

            if self.isEscape(c):
                if self.isEscapeDelimiter():
                    token.content.write(''.join(self.__delimiter))
                else:
                    unescaped = self.readEscape()
                    if unescaped == Constants.END_OF_STREAM:  # unexpected char after escape
                        token.content.write(chr(c))
                        token.content.write(chr(self.__reader.getLastChar()))
                    else:
                        token.content.write(chr(unescaped))
            elif self.isQuoteChar(c):
                if self.isQuoteChar(self.__reader.lookAhead0()):
                    c = self.__reader.read0()
                    token.content.write(chr(c))
                else:
                    while True:
                        c = self.__reader.read0()
                        if self.isDelimiter(c):
                            token.type = Type.TOKEN
                            return token
                        if self.isEndOfFile(c):
                            token.type = Type.EOF
                            token.isReady = True  # There is data at EOF
                            return token
                        if self.readEndOfLine(c):
                            token.type = Type.EORECORD
                            return token
                        if not chr(c).isspace():
                            raise IOError(
                                f"(line {self.getCurrentLineNumber()}) invalid char between encapsulated token and delimiter"
                            )
            elif self.isEndOfFile(c):
                raise IOError(
                    f"(startline {start_line_number}) EOF reached before encapsulated token finished"
                )
            else:
                token.content.write(chr(c))
    def __mapNullToDisabled(self, c: Optional[str]) -> str:
        return self.__DISABLED if c is None else c
    def __isMetaChar(self, ch: int) -> bool:
        return ch == self.__escape or ch == self.__quoteChar or ch == self.__commentStart
    def trimTrailingSpaces(self, buffer: typing.Union[typing.List[str], io.StringIO]) -> None:
        if isinstance(buffer, StringIO):
            content = buffer.getvalue()
            trimmed_content = content.rstrip()
            buffer.seek(0)
            buffer.truncate(0)
            buffer.write(trimmed_content)
        elif isinstance(buffer, list):
            while buffer and buffer[-1].isspace():
                buffer.pop()
    def readEscape(self) -> int:
        ch = self.__reader.read0()
        if ch == ord('r'):
            return ord(Constants.CR)
        elif ch == ord('n'):
            return ord(Constants.LF)
        elif ch == ord('t'):
            return ord(Constants.TAB)
        elif ch == ord('b'):
            return ord(Constants.BACKSPACE)
        elif ch == ord('f'):
            return ord(Constants.FF)
        elif ch in (ord(Constants.CR), ord(Constants.LF), ord(Constants.FF), ord(Constants.TAB), ord(Constants.BACKSPACE)):
            return ch
        elif ch == Constants.END_OF_STREAM:
            raise IOError("EOF whilst processing escape sequence")
        elif self.__isMetaChar(ch):
            return ch
        else:
            return Constants.END_OF_STREAM
    def readEndOfLine(self, ch: int) -> bool:
        if ch == ord(Constants.CR) and self.__reader.lookAhead0() == ord(Constants.LF):
            ch = self.__reader.read0()
            if not self.__firstEol:
                self.__firstEol = Constants.CRLF

        if not self.__firstEol:
            if ch == ord(Constants.LF):
                self.__firstEol = self.__LF_STRING
            elif ch == ord(Constants.CR):
                self.__firstEol = self.__CR_STRING

        return ch == ord(Constants.LF) or ch == ord(Constants.CR)
    def nextToken(self, token: Token) -> Token:
        last_char = self.__reader.getLastChar()
        c = self.__reader.read0()
        
        # Handle end of line
        eol = self.readEndOfLine(c)

        if self.__ignoreEmptyLines:
            while eol and self.isStartOfLine(last_char):
                last_char = c
                c = self.__reader.read0()
                eol = self.readEndOfLine(c)
                if self.isEndOfFile(c):
                    token.type = Constants.EOF
                    return token

        if self.isEndOfFile(last_char) or (not self.__isLastTokenDelimiter and self.isEndOfFile(c)):
            token.type = Constants.EOF
            return token

        if self.isStartOfLine(last_char) and self.isCommentStart(c):
            line = self.__reader.readLine()
            if line is None:
                token.type = Constants.EOF
                return token
            comment = line.strip()
            token.content.write(comment)
            token.type = Constants.COMMENT
            return token

        while token.type == Constants.INVALID:
            if self.__ignoreSurroundingSpaces:
                while chr(c).isspace() and not self.isDelimiter(c) and not eol:
                    c = self.__reader.read0()
                    eol = self.readEndOfLine(c)

            if self.isDelimiter(c):
                token.type = Constants.TOKEN
            elif eol:
                token.type = Constants.EORECORD
            elif self.isQuoteChar(c):
                self.__parseEncapsulatedToken(token)
            elif self.isEndOfFile(c):
                token.type = Constants.EOF
                token.isReady = True  # There is data at EOF
            else:
                self.__parseSimpleToken(token, c)

        return token
    def isStartOfLine(self, ch: int) -> bool:
        return ch == Constants.LF or ch == Constants.CR or ch == Constants.UNDEFINED
    def isQuoteChar(self, ch: int) -> bool:
        return ch == ord(self.__quoteChar)
    def isEscapeDelimiter(self) -> bool:
        self.__reader.lookAhead1(self.__escapeDelimiterBuf)
        if self.__escapeDelimiterBuf[0] != self.__delimiter[0]:
            return False
        for i in range(1, len(self.__delimiter)):
            if (self.__escapeDelimiterBuf[2 * i] != self.__delimiter[i] or
                    self.__escapeDelimiterBuf[2 * i - 1] != self.__escape):
                return False
        count = self.__reader.read1(self.__escapeDelimiterBuf, 0, len(self.__escapeDelimiterBuf))
        return count != Constants.END_OF_STREAM
    def isEscape(self, ch: int) -> bool:
        return ch == ord(self.__escape)
    def isEndOfFile(self, ch: int) -> bool:
        return ch == Constants.END_OF_STREAM
    def isDelimiter(self, ch: int) -> bool:
        self.__isLastTokenDelimiter = False
        if ch != self.__delimiter[0]:
            return False
        if len(self.__delimiter) == 1:
            self.__isLastTokenDelimiter = True
            return True
        self.__reader.lookAhead1(self.__delimiterBuf)
        for i in range(len(self.__delimiterBuf)):
            if self.__delimiterBuf[i] != self.__delimiter[i + 1]:
                return False
        count = self.__reader.read1(self.__delimiterBuf, 0, len(self.__delimiterBuf))
        self.__isLastTokenDelimiter = count != Constants.END_OF_STREAM
        return self.__isLastTokenDelimiter
    def isCommentStart(self, ch: int) -> bool:
        return ch == ord(self.__commentStart)
    def isClosed(self) -> bool:
        return self.__reader.isClosed()
    def getFirstEol(self) -> str:
        return self.__firstEol
    def getCurrentLineNumber(self) -> int:
        return self.__reader.getCurrentLineNumber()
    def getCharacterPosition(self) -> int:
        return self.__reader.getPosition()
    def __init__(self, format_: CSVFormat, reader: ExtendedBufferedReader) -> None:
        self.__reader = reader
        self.__delimiter = list(format_.getDelimiterString())
        self.__escape = self.__mapNullToDisabled(format_.getEscapeCharacter())
        self.__quoteChar = self.__mapNullToDisabled(format_.getQuoteCharacter())
        self.__commentStart = self.__mapNullToDisabled(format_.getCommentMarker())
        self.__ignoreSurroundingSpaces = format_.getIgnoreSurroundingSpaces()
        self.__ignoreEmptyLines = format_.getIgnoreEmptyLines()
        self.__delimiterBuf = ['\u0000'] * (len(self.__delimiter) - 1) if len(self.__delimiter) > 1 else []
        self.__escapeDelimiterBuf = ['\u0000'] * (2 * len(self.__delimiter) - 1) if len(self.__delimiter) > 0 else []

# ---- AlphaTrans module QuoteMode ----
import re
import io


class QuoteMode:

    NONE: QuoteMode = None

    NON_NUMERIC: QuoteMode = None

    MINIMAL: QuoteMode = None

    ALL_NON_NULL: QuoteMode = None

    ALL: QuoteMode = None


# ---- AlphaTrans module CSVParser ----
import time
import copy
import re
import collections
import enum
import pathlib
from io import IOBase
from io import StringIO
import io
from io import BytesIO
import numbers
import typing
from typing import *
import os
import urllib


class CSVParser():

    __reusableToken: Token = Token()
    __characterOffset: int = 0

    __recordNumber: int = 0

    __recordList: typing.List[str] = []

    __csvRecordIterator: CSVRecordIterator = None

    __lexer: Lexer = None

    __headers: Headers = None

    __format: CSVFormat = None

    __trailerComment: str = ''

    __headerComment: str = ''

    def iterator(self) -> typing.Iterator[CSVRecord]:
        return self.__csvRecordIterator
    def close(self) -> None:
        if self.__lexer is not None:
            self.__lexer.close()
    @staticmethod
    def parse5(url: typing.Union[urllib.parse.ParseResult, urllib.parse.SplitResult, urllib.parse.DefragResult, str], charset: str, format_: CSVFormat) -> CSVParser:
        if url is None:
            raise ValueError("url cannot be None")
        if charset is None:
            raise ValueError("charset cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")

        with urllib.request.urlopen(url) as response:
            reader = io.TextIOWrapper(response, encoding=charset)
            return CSVParser.CSVParser1(reader, format_)
    @staticmethod
    def parse2(path: Path, charset: str, format_: CSVFormat) -> CSVParser:
        if path is None:
            raise ValueError("path cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")
        with path.open('rb') as inputStream:
            return CSVParser.parse1(inputStream, charset, format_)
    @staticmethod
    def parse1(inputStream: typing.Union[io.BytesIO, io.StringIO, io.BufferedReader], charset: str, format_: CSVFormat) -> CSVParser:
        if inputStream is None:
            raise ValueError("inputStream cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")
        reader = io.TextIOWrapper(inputStream, encoding=charset)
        return CSVParser.parse3(reader, format_)
    def __addRecordValue(self, lastRecord: bool) -> None:
        input_ = self.__format.trim1(self.__reusableToken.content.getvalue())
        if lastRecord and not input_ and self.__format.getTrailingDelimiter():
            return
        self.__recordList.append(self.__handleNull(input_))
    def stream(self) -> typing.Iterable[CSVRecord]:
        return iter(self.iterator())
    def isClosed(self) -> bool:
        return self.__lexer.isClosed()
    def hasTrailerComment(self) -> bool:
        return self.__trailerComment is not None
    def hasHeaderComment(self) -> bool:
        return self.__headerComment is not None
    def getTrailerComment(self) -> str:
        return self.__trailerComment
    def getRecords(self) -> typing.List[CSVRecord]:
        return list(self.stream())
    def getRecordNumber(self) -> int:
        return self.__recordNumber
    def getHeaderNames(self) -> typing.List[str]:
        return list(self.__headers.headerNames)
    def getHeaderMap(self) -> typing.Optional[typing.Dict[str, int]]:
        if self.__headers.headerMap is None:
            return None
        map = self.__createEmptyHeaderMap()
        map.update(self.__headers.headerMap)
        return map
    def getHeaderComment(self) -> str:
        return self.__headerComment
    def getFirstEndOfLine(self) -> str:
        return self.__lexer.getFirstEol()
    def getCurrentLineNumber(self) -> int:
        return self.__lexer.getCurrentLineNumber()
    @staticmethod
    def CSVParser1(reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], format_: CSVFormat) -> CSVParser:
        return CSVParser(reader, format_, 0, 1)
    def __init__(self, reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], format_: CSVFormat, characterOffset: int, recordNumber: int) -> None:
        if reader is None:
            raise ValueError("reader cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")

        self.__format = format_.copy()
        self.__lexer = Lexer(format_, ExtendedBufferedReader(reader))
        self.__csvRecordIterator = CSVRecordIterator()
        self.__headers = self.__createHeaders()
        self.__characterOffset = characterOffset
        self.__recordNumber = recordNumber - 1
    @staticmethod
    def parse4(string: str, format_: CSVFormat) -> CSVParser:
        if string is None:
            raise ValueError("string must not be None")
        if format_ is None:
            raise ValueError("format must not be None")
        
        return CSVParser.CSVParser1(StringIO(string), format_)
    @staticmethod
    def parse3(reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], format_: CSVFormat) -> CSVParser:
        return CSVParser.CSVParser1(reader, format_)
    @staticmethod
    def parse0(file: pathlib.Path, charset: str, format_: CSVFormat) -> CSVParser:
        if file is None:
            raise ValueError("file cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")
        return CSVParser.parse2(file, charset, format_)
    def __isStrictQuoteMode(self) -> bool:
        return self.__format is not None and self.__format.getQuoteMode() in {QuoteMode.ALL_NON_NULL, QuoteMode.NON_NUMERIC}
    def __handleNull(self, input_: str) -> str:
        is_quoted = self.__reusableToken.isQuoted
        null_string = self.__format.getNullString()
        strict_quote_mode = self.__isStrictQuoteMode()

        if input_ == null_string:
            return input_ if strict_quote_mode and is_quoted else None

        return None if strict_quote_mode and null_string is None and not input_ and not is_quoted else input_
    def __createHeaders(self) -> Headers:
        hdr_map = None
        header_names = None
        format_header = self.__format.getHeader()

        if format_header is not None:
            hdr_map = self.__createEmptyHeaderMap()
            header_record = None

            if len(format_header) == 0:
                next_record = self.nextRecord()
                if next_record is not None:
                    header_record = next_record.values()
                    self.__headerComment = next_record.getComment()
            else:
                if self.__format.getSkipHeaderRecord():
                    next_record = self.nextRecord()
                    if next_record is not None:
                        self.__headerComment = next_record.getComment()
                header_record = format_header

            if header_record is not None:
                observed_missing = False
                for i, header in enumerate(header_record):
                    blank_header = CSVFormat.isBlank(header)
                    if blank_header and not self.__format.getAllowMissingColumnNames():
                        raise ValueError(
                            f"A header name is missing in {header_record}"
                        )

                    contains_header = blank_header if observed_missing else header in hdr_map
                    header_mode = self.__format.getDuplicateHeaderMode()
                    duplicates_allowed = header_mode == DuplicateHeaderMode.ALLOW_ALL
                    empty_duplicates_allowed = header_mode == DuplicateHeaderMode.ALLOW_EMPTY

                    if contains_header and not duplicates_allowed and not (blank_header and empty_duplicates_allowed):
                        raise ValueError(
                            f'The header contains a duplicate name: "{header}" in {header_record}. '
                            f"If this is valid then use CSVFormat.Builder.setDuplicateHeaderMode()."
                        )

                    observed_missing |= blank_header
                    if header is not None:
                        hdr_map[header] = i
                        if header_names is None:
                            header_names = []
                        header_names.append(header)

        if header_names is None:
            header_names = []  # immutable
        else:
            header_names = tuple(header_names)  # make immutable

        return Headers(hdr_map, header_names)
    def __createEmptyHeaderMap(self) -> typing.Dict[str, int]:
        return dict() if not self.__format.getIgnoreHeaderCase() else collections.defaultdict(int)
    def nextRecord(self) -> CSVRecord:
        result = None
        self.__recordList.clear()
        sb = None
        start_char_position = self.__lexer.getCharacterPosition() + self.__characterOffset

        while True:
            self.__reusableToken.reset()
            self.__lexer.nextToken(self.__reusableToken)

            if self.__reusableToken.type == Constants.TOKEN:
                self.__addRecordValue(False)
            elif self.__reusableToken.type == Constants.EORECORD:
                self.__addRecordValue(True)
            elif self.__reusableToken.type == Constants.EOF:
                if self.__reusableToken.isReady:
                    self.__addRecordValue(True)
                elif sb is not None:
                    self.__trailerComment = sb.getvalue()
                break
            elif self.__reusableToken.type == Constants.INVALID:
                raise IOError(
                    f"(line {self.getCurrentLineNumber()}) invalid parse sequence"
                )
            elif self.__reusableToken.type == Constants.COMMENT:
                if sb is None:
                    sb = io.StringIO()
                else:
                    sb.write(Constants.LF)
                sb.write(self.__reusableToken.content.getvalue())
                self.__reusableToken.type = Constants.TOKEN  # Read another token
            else:
                raise RuntimeError(
                    f"Unexpected Token type: {self.__reusableToken.type}"
                )

        if self.__recordList:
            self.__recordNumber += 1
            comment = None if sb is None else sb.getvalue()
            result = CSVRecord(
                self,
                self.__recordList.copy(),
                comment,
                self.__recordNumber,
                start_char_position,
            )

        return result
    def getHeaderMapRaw(self) -> typing.Dict[str, int]:
        return self.__headers.headerMap
class CSVRecordIterator():

    __current: CSVRecord = None

    def remove(self) -> None:
        raise NotImplementedError("NotImplementedError")
    def next_(self) -> CSVRecord:
        if CSVParser().isClosed():
            raise RuntimeError("CSVParser has been closed")
        
        next_record = self.__current
        self.__current = None

        if next_record is None:
            next_record = self.__getNextRecord()
            if next_record is None:
                raise RuntimeError("No more CSV records available")
        
        return next_record
    def hasNext(self) -> bool:
        if CSVParser().isClosed():
            return False
        if self.__current is None:
            self.__current = self.__getNextRecord()
        return self.__current is not None
    def __getNextRecord(self) -> CSVRecord:
        try:
            return CSVParser().nextRecord()
        except IOError as e:
            raise UncheckedOSError(
                f"{e.__class__.__name__} reading next record: {str(e)}"
            ) from e
class Headers:

    headerNames: typing.List[str] = None

    headerMap: typing.Dict[str, int] = None

    def __init__(self, headerMap: typing.Dict[str, int], headerNames: typing.List[str]) -> None:
        self.headerMap = headerMap
        self.headerNames = headerNames

# ---- AlphaTrans module IOUtils ----
import time
import copy
import re
from io import IOBase
from io import StringIO
import io
import typing
from typing import *


class IOUtils:

    DEFAULT_BUFFER_SIZE: int = 1024 * 4
    __EOF: int = -1
    @staticmethod
    def rethrow(throwable: BaseException) -> RuntimeError:
        raise throwable

    @staticmethod

    def copyLarge1(input_: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], output: typing.Union[io.TextIOWrapper, io.BufferedWriter, io.TextIOBase], buffer: typing.List[str]) -> int:

        pass # LLM could not translate this method


    @staticmethod
    def copyLarge0(input_: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], output: typing.Union[io.TextIOWrapper, io.BufferedWriter, io.TextIOBase]) -> int:
        return IOUtils.copyLarge1(input_, output, [''] * IOUtils.DEFAULT_BUFFER_SIZE)

    @staticmethod

    def copy1(input_: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], output: typing.Union[typing.List, io.TextIOBase], buffer: typing.Union[str, typing.List[str], io.StringIO]) -> int:

        pass # LLM could not translate this method


    @staticmethod
    def copy0(input_: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], output: typing.Union[typing.List, io.TextIOBase]) -> int:
        return IOUtils.copy1(input_, output, io.StringIO(' ' * IOUtils.DEFAULT_BUFFER_SIZE))
    def __init__(self) -> None:
        raise NotImplementedError("This class cannot be instantiated")

# ---- AlphaTrans module CSVPrinter ----
import copy
import re
from io import IOBase
import io
import typing
from typing import *
import os


class CSVPrinter(io.BufferedIOBase):

    __newRecord: bool = True
    __format: CSVFormat = None

    __appendable: typing.Union[typing.List, io.TextIOBase] = None

    def flush(self) -> None:
        if isinstance(self.__appendable, io.IOBase) or hasattr(self.__appendable, "flush"):
            self.__appendable.flush()
    def close(self) -> None:
        self.close1(True)
    def printRecords1(self, *values: typing.Any) -> None:
        self.printRecords0(list(values))
    def printRecords0(self, values: typing.Iterable[typing.Any]) -> None:
        for value in values:
            self.__printRecordObject(value)
    def printRecord2(self, values: typing.Iterable[typing.Any]) -> None:
        for t in values:
            try:
                self.print(t)
            except IOError as e:
                raise IOUtils.rethrow(e)
        self.println()
    def printRecord1(self, values: typing.List[typing.Any]) -> None:
        self.printRecord0(values)
    def printRecord0(self, values: typing.Iterable[typing.Any]) -> None:
        for value in values:
            self.print_(value)
        self.println()
    def println(self) -> None:
        self.__format.println(self.__appendable)
        self.__newRecord = True
    def printComment(self, comment: str) -> None:
        if comment is None or not self.__format.isCommentMarkerSet():
            return
        if not self.__newRecord:
            self.println()
        self.__appendable.write(self.__format.getCommentMarker())
        self.__appendable.write(Constants.SP)
        i = 0
        while i < len(comment):
            c = comment[i]
            if c == Constants.CR:
                if i + 1 < len(comment) and comment[i + 1] == Constants.LF:
                    i += 1
                self.println()
                self.__appendable.write(self.__format.getCommentMarker())
                self.__appendable.write(Constants.SP)
            elif c == Constants.LF:
                self.println()
                self.__appendable.write(self.__format.getCommentMarker())
                self.__appendable.write(Constants.SP)
            else:
                self.__appendable.write(c)
            i += 1
        self.println()
    def print_(self, value: typing.Any) -> None:
        self.__format.print2(value, self.__appendable, self.__newRecord)
        self.__newRecord = False
    def getOut(self) -> typing.Union[typing.List, io.TextIOBase]:
        return self.__appendable
    def close1(self, flush: bool) -> None:
        if flush or self.__format.getAutoFlush():
            self.flush()
        if isinstance(self.__appendable, io.IOBase):
            self.__appendable.close()
    def close0(self) -> None:
        self.close1(False)
    def __init__(self, appendable: typing.Union[typing.List, io.TextIOBase], format_: CSVFormat) -> None:
        if appendable is None:
            raise ValueError("appendable cannot be None")
        if format_ is None:
            raise ValueError("format cannot be None")

        self.__appendable = appendable
        self.__format = format_.copy()

        header_comments = format_.getHeaderComments()
        if header_comments is not None:
            for line in header_comments:
                self.printComment(line)

        if format_.getHeader() is not None and not format_.getSkipHeaderRecord():
            self.printRecord1(format_.getHeader())
    def __printRecordObject(self, value: typing.Any) -> None:
        if isinstance(value, (list, tuple)):  # Equivalent to Object[] in Java
            self.printRecord1(value)
        elif isinstance(value, Iterable) and not isinstance(value, (str, bytes)):  # Check for Iterable but exclude strings/bytes
            self.printRecord0(value)
        else:
            self.printRecord1(value)

# ---- AlphaTrans module CSVFormat ----
import time
import copy
import re
import sys
import enum
from io import StringIO
import pathlib
from io import IOBase
import io
import typing
from typing import *
import os


class CSVFormat():

    DEFAULT: CSVFormat = None
    __trim: bool = False

    __trailingDelimiter: bool = False

    __skipHeaderRecord: bool = False

    __recordSeparator: str = ''

    __quoteMode: QuoteMode = None

    __quotedNullString: str = ''

    __quoteCharacter: str = ''

    __nullString: str = ''

    __ignoreSurroundingSpaces: bool = False

    __ignoreHeaderCase: bool = False

    __ignoreEmptyLines: bool = False

    __headerComments: typing.List[typing.List[str]] = None

    __headers: typing.List[typing.List[str]] = None

    __escapeCharacter: str = ''

    __delimiter: str = ''

    __commentMarker: str = ''

    __autoFlush: bool = False

    __allowMissingColumnNames: bool = False

    __duplicateHeaderMode: DuplicateHeaderMode = None

    __serialVersionUID: int = 2

    TDF: CSVFormat = None # LLM could not translate this field


    RFC4180: CSVFormat = None # LLM could not translate this field


    POSTGRESQL_TEXT: CSVFormat = None # LLM could not translate this field


    POSTGRESQL_CSV: CSVFormat = None # LLM could not translate this field


    ORACLE: CSVFormat = None # LLM could not translate this field


    MYSQL: CSVFormat = None # LLM could not translate this field


    MONGODB_TSV: CSVFormat = None # LLM could not translate this field


    MONGODB_CSV: CSVFormat = None # LLM could not translate this field


    INFORMIX_UNLOAD_CSV: CSVFormat = None # LLM could not translate this field


    INFORMIX_UNLOAD: CSVFormat = None # LLM could not translate this field


    EXCEL: CSVFormat = None # LLM could not translate this field



    @staticmethod
    def initialize_fields() -> None:
        CSVFormat.DEFAULT: CSVFormat = CSVFormat(        0,        False,        False,        Constants.COMMA,        None,        None,        False,        False,        None,        None,        False,        Constants.DOUBLE_QUOTE_CHAR,        None,        True,        DuplicateHeaderMode.ALLOW_ALL,        None,        False,        False,        None,        Constants.CRLF    )

    def withTrim1(self, trim: bool) -> CSVFormat:
        return self.builder().setTrim(trim).build()
    def withTrim0(self) -> CSVFormat:
        return self.builder().setTrim(True).build()
    def withTrailingDelimiter1(self, trailingDelimiter: bool) -> CSVFormat:
        return self.builder().setTrailingDelimiter(trailingDelimiter).build()
    def withTrailingDelimiter0(self) -> CSVFormat:
        return self.builder().setTrailingDelimiter(True).build()
    def withSystemRecordSeparator(self) -> CSVFormat:
        return self.builder().setRecordSeparator1(os.linesep).build()
    def withSkipHeaderRecord1(self, skipHeaderRecord: bool) -> CSVFormat:
        return self.builder().setSkipHeaderRecord(skipHeaderRecord).build()
    def withSkipHeaderRecord0(self) -> CSVFormat:
        return self.builder().setSkipHeaderRecord(True).build()
    def withRecordSeparator1(self, recordSeparator: str) -> CSVFormat:
        return self.builder().setRecordSeparator1(recordSeparator).build()
    def withRecordSeparator0(self, recordSeparator: str) -> CSVFormat:
        return self.builder().setRecordSeparator0(recordSeparator).build()
    def withQuoteMode(self, quoteMode: QuoteMode) -> CSVFormat:
        return self.builder().setQuoteMode(quoteMode).build()
    def withQuote1(self, quoteChar: str) -> CSVFormat:
        return self.builder().setQuote1(quoteChar).build()
    def withQuote0(self, quoteChar: str) -> CSVFormat:
        return self.builder().setQuote0(quoteChar).build()
    def withNullString(self, nullString: str) -> CSVFormat:
        return self.builder().setNullString(nullString).build()
    def withIgnoreSurroundingSpaces1(self, ignoreSurroundingSpaces: bool) -> CSVFormat:
        return self.builder().setIgnoreSurroundingSpaces(ignoreSurroundingSpaces).build()
    def withIgnoreSurroundingSpaces0(self) -> CSVFormat:
        return self.builder().setIgnoreSurroundingSpaces(True).build()
    def withIgnoreHeaderCase1(self, ignoreHeaderCase: bool) -> CSVFormat:
        return self.builder().setIgnoreHeaderCase(ignoreHeaderCase).build()
    def withIgnoreHeaderCase0(self) -> CSVFormat:
        return self.builder().setIgnoreHeaderCase(True).build()
    def withIgnoreEmptyLines1(self, ignoreEmptyLines: bool) -> CSVFormat:
        return self.builder().setIgnoreEmptyLines(ignoreEmptyLines).build()
    def withIgnoreEmptyLines0(self) -> CSVFormat:
        return self.builder().setIgnoreEmptyLines(True).build()
    def withHeaderComments(self, headerComments: typing.List[typing.Any]) -> CSVFormat:
        return self.builder().setHeaderComments0(headerComments).build()
    def withEscape1(self, escape: str) -> CSVFormat:
        return self.builder().setEscape1(escape).build()
    def withEscape0(self, escape: str) -> CSVFormat:
        return self.builder().setEscape0(escape).build()
    def withDelimiter(self, delimiter: str) -> CSVFormat:
        return self.builder().setDelimiter0(delimiter).build()
    def withCommentMarker1(self, commentMarker: str) -> CSVFormat:
        return self.builder().setCommentMarker1(commentMarker).build()
    def withCommentMarker0(self, commentMarker: str) -> CSVFormat:
        return self.builder().setCommentMarker0(commentMarker).build()
    def withAutoFlush(self, autoFlush: bool) -> CSVFormat:
        return self.builder().setAutoFlush(autoFlush).build()
    def withAllowMissingColumnNames1(self, allowMissingColumnNames: bool) -> CSVFormat:
        return self.builder().setAllowMissingColumnNames(allowMissingColumnNames).build()
    def withAllowMissingColumnNames0(self) -> CSVFormat:
        return self.builder().setAllowMissingColumnNames(True).build()
    def withAllowDuplicateHeaderNames1(self, allowDuplicateHeaderNames: bool) -> CSVFormat:
        mode = DuplicateHeaderMode.ALLOW_ALL if allowDuplicateHeaderNames else DuplicateHeaderMode.ALLOW_EMPTY
        return self.builder().setDuplicateHeaderMode(mode).build()
    def withAllowDuplicateHeaderNames0(self) -> CSVFormat:
        return self.builder().setDuplicateHeaderMode(DuplicateHeaderMode.ALLOW_ALL).build()
    def toString(self) -> str:
        sb = []
        sb.append(f"Delimiter=<{self.__delimiter}>")
        if self.isEscapeCharacterSet():
            sb.append(f" Escape=<{self.__escapeCharacter}>")
        if self.isQuoteCharacterSet():
            sb.append(f" QuoteChar=<{self.__quoteCharacter}>")
        if self.__quoteMode is not None:
            sb.append(f" QuoteMode=<{self.__quoteMode}>")
        if self.isCommentMarkerSet():
            sb.append(f" CommentStart=<{self.__commentMarker}>")
        if self.isNullStringSet():
            sb.append(f" NullString=<{self.__nullString}>")
        if self.__recordSeparator is not None:
            sb.append(f" RecordSeparator=<{self.__recordSeparator}>")
        if hasattr(self, '_CSVFormat__ignoreEmptyLines') and self.getIgnoreEmptyLines():
            sb.append(" EmptyLines:ignored")
        if hasattr(self, '_CSVFormat__ignoreSurroundingSpaces') and self.getIgnoreSurroundingSpaces():
            sb.append(" SurroundingSpaces:ignored")
        if hasattr(self, '_CSVFormat__ignoreHeaderCase') and self.getIgnoreHeaderCase():
            sb.append(" IgnoreHeaderCase:ignored")
        sb.append(f" SkipHeaderRecord:{self.__skipHeaderRecord}")
        if self.__headerComments is not None:
            sb.append(f" HeaderComments:{self.__headerComments}")
        if self.__headers is not None:
            sb.append(f" Header:{self.__headers}")
        return " ".join(sb)
    def print4(self, out: Path, charset: str) -> CSVPrinter:
        return self.print0(out.open(mode='w', encoding=charset))
    def print1(self, out: pathlib.Path, charset: str) -> CSVPrinter:
        with out.open('w', encoding=charset) as file:
            return CSVPrinter(file, self)
    def hashCode(self) -> int:
        prime = 31
        result = 1
        result = prime * result + hash(tuple(self.__headers)) if self.__headers else 0
        result = prime * result + hash(tuple(self.__headerComments)) if self.__headerComments else 0
        result = prime * result + hash((
            self.__duplicateHeaderMode,
            self.__allowMissingColumnNames,
            self.__autoFlush,
            self.__commentMarker,
            self.__delimiter,
            self.__escapeCharacter,
            self.__ignoreEmptyLines,
            self.__ignoreHeaderCase,
            self.__ignoreSurroundingSpaces,
            self.__nullString,
            self.__quoteCharacter,
            self.__quoteMode,
            self.__quotedNullString,
            self.__recordSeparator,
            self.__skipHeaderRecord,
            self.__trailingDelimiter,
            self.__trim
        ))
        return result
    def getDelimiter(self) -> str:
        return self.__delimiter[0]
    def getAllowDuplicateHeaderNames(self) -> bool:
        return self.__duplicateHeaderMode == DuplicateHeaderMode.ALLOW_ALL
    def equals(self, obj: typing.Any) -> bool:
        if self is obj:
            return True
        if obj is None or not isinstance(obj, CSVFormat):
            return False
        return (
            self.__duplicateHeaderMode == obj.__duplicateHeaderMode
            and self.__allowMissingColumnNames == obj.__allowMissingColumnNames
            and self.__autoFlush == obj.__autoFlush
            and self.__commentMarker == obj.__commentMarker
            and self.__delimiter == obj.__delimiter
            and self.__escapeCharacter == obj.__escapeCharacter
            and (self.__headers == obj.__headers if self.__headers is not None and obj.__headers is not None else self.__headers is obj.__headers)
            and (self.__headerComments == obj.__headerComments if self.__headerComments is not None and obj.__headerComments is not None else self.__headerComments is obj.__headerComments)
            and self.__ignoreEmptyLines == obj.__ignoreEmptyLines
            and self.__ignoreHeaderCase == obj.__ignoreHeaderCase
            and self.__ignoreSurroundingSpaces == obj.__ignoreSurroundingSpaces
            and self.__nullString == obj.__nullString
            and self.__quoteCharacter == obj.__quoteCharacter
            and self.__quoteMode == obj.__quoteMode
            and self.__quotedNullString == obj.__quotedNullString
            and self.__recordSeparator == obj.__recordSeparator
            and self.__skipHeaderRecord == obj.__skipHeaderRecord
            and self.__trailingDelimiter == obj.__trailingDelimiter
            and self.__trim == obj.__trim
        )
    @staticmethod
    def clone(values: typing.List[typing.Any]) -> typing.List[typing.Any]:
        return None if values is None else values[:]
    def printRecord(self, appendable: typing.Union[typing.List, io.TextIOBase], values: typing.List[typing.Any]) -> None:
        for i, value in enumerate(values):
            self.print2(value, appendable, i == 0)
        self.println(appendable)
    def println(self, appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        if self.getTrailingDelimiter():
            self.__append1(self.getDelimiterString(), appendable)
        if self.__recordSeparator is not None:
            self.__append1(self.__recordSeparator, appendable)
    def printer(self) -> CSVPrinter:
        return CSVPrinter(sys.stdout, self)
    def print2(self, value: typing.Any, out: typing.Union[typing.List, io.TextIOBase], newRecord: bool) -> None:
        if value is None:
            if self.__nullString is None:
                charSequence = Constants.EMPTY
            elif self.__quoteMode == QuoteMode.ALL:
                charSequence = self.__quotedNullString
            else:
                charSequence = self.__nullString
        elif isinstance(value, str):
            charSequence = value
        elif isinstance(value, io.TextIOBase):
            self.__print5(value, out, newRecord)
            return
        else:
            charSequence = str(value)
        
        charSequence = self.trim0(charSequence) if self.getTrim() else charSequence
        self.__print3(value, charSequence, out, newRecord)
    def print0(self, out: typing.Union[typing.List, io.TextIOBase]) -> CSVPrinter:
        return CSVPrinter(out, self)
    def parse(self, reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase]) -> CSVParser:
        return CSVParser.CSVParser1(reader, self)
    def isQuoteCharacterSet(self) -> bool:
        return self.__quoteCharacter is not None
    def isNullStringSet(self) -> bool:
        return self.__nullString is not None
    def isEscapeCharacterSet(self) -> bool:
        return self.__escapeCharacter is not None
    def isCommentMarkerSet(self) -> bool:
        return self.__commentMarker is not None
    def getTrim(self) -> bool:
        return self.__trim
    def getTrailingDelimiter(self) -> bool:
        return self.__trailingDelimiter
    def getSkipHeaderRecord(self) -> bool:
        return self.__skipHeaderRecord
    def getRecordSeparator(self) -> str:
        return self.__recordSeparator
    def getQuoteMode(self) -> QuoteMode:
        return self.__quoteMode
    def getQuoteCharacter(self) -> Optional[str]:
        return self.__quoteCharacter if self.__quoteCharacter else None
    def getNullString(self) -> str:
        return self.__nullString
    def getIgnoreSurroundingSpaces(self) -> bool:
        return self.__ignoreSurroundingSpaces
    def getIgnoreHeaderCase(self) -> bool:
        return self.__ignoreHeaderCase
    def getIgnoreEmptyLines(self) -> bool:
        return self.__ignoreEmptyLines
    def getHeaderComments(self) -> typing.Optional[typing.List[str]]:
        return self.__headerComments.copy() if self.__headerComments is not None else None
    def getHeader(self) -> typing.Optional[typing.List[str]]:
        return self.__headers.copy() if self.__headers is not None else None
    def getEscapeCharacter(self) -> Optional[str]:
        return self.__escapeCharacter if self.__escapeCharacter else None
    def getDuplicateHeaderMode(self) -> DuplicateHeaderMode:
        return self.__duplicateHeaderMode
    def getDelimiterString(self) -> str:
        return self.__delimiter
    def getCommentMarker(self) -> Optional[str]:
        return self.__commentMarker if self.__commentMarker else None
    def getAutoFlush(self) -> bool:
        return self.__autoFlush
    def getAllowMissingColumnNames(self) -> bool:
        return self.__allowMissingColumnNames
    def format_(self, values: typing.List[typing.Any]) -> str:
        out = io.StringIO()
        try:
            csv_printer = CSVPrinter(out, self)
            csv_printer.printRecord1(values)
            res = out.getvalue()
            len_ = len(res) - len(self.__recordSeparator) if self.__recordSeparator else len(res)
            return res[:len_]
        except IOError as e:
            raise RuntimeError(e)
    def builder(self) -> Builder:
        return Builder.create1(self)

    def __init__(self, constructorId: int, autoFlush: bool, skipHeaderRecord: bool, delimiter: str, nullString: str, escape: str, ignoreSurroundingSpaces: bool, trim: bool, builder: Builder, commentStart: str, ignoreHeaderCase: bool, quoteChar: str, quoteMode: QuoteMode, ignoreEmptyLines: bool, duplicateHeaderMode: DuplicateHeaderMode, header: typing.List[typing.List[str]], allowMissingColumnNames: bool, trailingDelimiter: bool, headerComments: typing.List[typing.Any], recordSeparator: str) -> None:

        pass # LLM could not translate this method


    @staticmethod
    def valueOf(format_: str) -> CSVFormat:
        return Predefined.__dict__[format_].getFormat()
    @staticmethod
    def trim0(charSequence: str) -> str:
        if isinstance(charSequence, str):
            return charSequence.strip()
        
        count = len(charSequence)
        length = count
        pos = 0

        while pos < length and CSVFormat.__isTrimChar1(charSequence, pos):
            pos += 1
        while pos < length and CSVFormat.__isTrimChar1(charSequence, length - 1):
            length -= 1
        
        return charSequence[pos:length] if pos > 0 or length < count else charSequence
    @staticmethod
    def toStringArray(values: typing.Optional[typing.List[typing.Any]]) -> typing.Optional[typing.List[str]]:
        if values is None:
            return None
        return [str(value) if value is not None else None for value in values]
    @staticmethod
    def newFormat(delimiter: str) -> CSVFormat:
        return CSVFormat(
            constructorId=0,
            autoFlush=False,
            skipHeaderRecord=False,
            delimiter=delimiter,
            nullString=None,
            escape=None,
            ignoreSurroundingSpaces=False,
            trim=False,
            builder=None,
            commentStart=None,
            ignoreHeaderCase=False,
            quoteChar=None,
            quoteMode=None,
            ignoreEmptyLines=False,
            duplicateHeaderMode=DuplicateHeaderMode.ALLOW_ALL,
            header=None,
            allowMissingColumnNames=False,
            trailingDelimiter=False,
            headerComments=None,
            recordSeparator=None
        )
    @staticmethod
    def isBlank(value: str) -> bool:
        return value is None or value.strip() == ""
    def __validate(self) -> None:
        if self.__containsLineBreak(self.__delimiter):
            raise ValueError("The delimiter cannot be a line break")

        if self.__quoteCharacter and self.__contains(self.__delimiter, self.__quoteCharacter):
            raise ValueError(
                f"The quoteChar character and the delimiter cannot be the same ('{self.__quoteCharacter}')"
            )

        if self.__escapeCharacter and self.__contains(self.__delimiter, self.__escapeCharacter):
            raise ValueError(
                f"The escape character and the delimiter cannot be the same ('{self.__escapeCharacter}')"
            )

        if self.__commentMarker and self.__contains(self.__delimiter, self.__commentMarker):
            raise ValueError(
                f"The comment start character and the delimiter cannot be the same ('{self.__commentMarker}')"
            )

        if self.__quoteCharacter and self.__quoteCharacter == self.__commentMarker:
            raise ValueError(
                f"The comment start character and the quoteChar cannot be the same ('{self.__commentMarker}')"
            )

        if self.__escapeCharacter and self.__escapeCharacter == self.__commentMarker:
            raise ValueError(
                f"The comment start and the escape character cannot be the same ('{self.__commentMarker}')"
            )

        if not self.__escapeCharacter and self.__quoteMode == QuoteMode.NONE:
            raise ValueError("No quotes mode set but no escape character is set")

        if self.__headers and self.__duplicateHeaderMode != DuplicateHeaderMode.ALLOW_ALL:
            dup_check_set = set()
            empty_duplicates_allowed = self.__duplicateHeaderMode == DuplicateHeaderMode.ALLOW_EMPTY
            for header in self.__headers:
                blank = self.isBlank(header)
                contains_header = not dup_check_set.add("" if blank else header)
                if contains_header and not (blank and empty_duplicates_allowed):
                    raise ValueError(
                        f'The header contains a duplicate name: "{header}" in {self.__headers}. '
                        "If this is valid then use CSVFormat.Builder.setDuplicateHeaderMode()."
                    )
    def __printWithQuotes1(self, reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        if self.getQuoteMode() == QuoteMode.NONE:
            self.__printWithEscapes1(reader, appendable)
            return

        pos = 0
        quote = self.getQuoteCharacter()
        builder = []

        self.__append0(quote, appendable)

        while True:
            c = reader.read(1)
            if not c:  # End of stream
                break

            builder.append(c)
            if c == quote:
                if pos > 0:
                    self.__append1(''.join(builder[:pos]), appendable)
                    self.__append0(quote, appendable)
                    builder = []
                    pos = -1

                self.__append0(c, appendable)

            pos += 1

        if pos > 0:
            self.__append1(''.join(builder[:pos]), appendable)

        self.__append0(quote, appendable)
    def __printWithQuotes0(self, object_: typing.Any, charSeq: str, out: typing.Union[typing.List, io.TextIOBase], newRecord: bool) -> None:
        quote = False
        start = 0
        pos = 0
        length = len(charSeq)

        delim = list(self.getDelimiterString())
        delimLength = len(delim)
        quoteChar = self.getQuoteCharacter()
        escapeChar = self.getEscapeCharacter() if self.isEscapeCharacterSet() else quoteChar

        quoteModePolicy = self.getQuoteMode()
        if quoteModePolicy is None:
            quoteModePolicy = QuoteMode.MINIMAL

        if quoteModePolicy == QuoteMode.ALL or quoteModePolicy == QuoteMode.ALL_NON_NULL:
            quote = True
        elif quoteModePolicy == QuoteMode.NON_NUMERIC:
            quote = not isinstance(object_, (int, float))
        elif quoteModePolicy == QuoteMode.NONE:
            self.__printWithEscapes0(charSeq, out)
            return
        elif quoteModePolicy == QuoteMode.MINIMAL:
            if length <= 0:
                if newRecord:
                    quote = True
            else:
                c = charSeq[pos]
                if ord(c) <= ord(Constants.COMMENT):
                    quote = True
                else:
                    while pos < length:
                        c = charSeq[pos]
                        if (c == Constants.LF or c == Constants.CR or c == quoteChar or c == escapeChar or
                                self.__isDelimiter(c, charSeq, pos, delim, delimLength)):
                            quote = True
                            break
                        pos += 1

                    if not quote:
                        pos = length - 1
                        c = charSeq[pos]
                        if self.__isTrimChar0(c):
                            quote = True

            if not quote:
                out.write(charSeq[start:length])
                return
        else:
            raise ValueError(f"Unexpected Quote value: {quoteModePolicy}")

        if not quote:
            out.write(charSeq[start:length])
            return

        out.write(quoteChar)

        while pos < length:
            c = charSeq[pos]
            if c == quoteChar or c == escapeChar:
                out.write(charSeq[start:pos])
                out.write(escapeChar)  # now output the escape
                start = pos  # and restart with the matched char
            pos += 1

        out.write(charSeq[start:pos])
        out.write(quoteChar)
    def __printWithEscapes1(self, reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        start = 0
        pos = 0

        # Temporary reader on input reader
        bufferedReader = ExtendedBufferedReader(reader)
        delim = list(self.getDelimiterString())
        delimLength = len(delim)
        escape = self.getEscapeCharacter()
        builder = []

        while True:
            c = bufferedReader.read0()
            if c == Constants.END_OF_STREAM:
                break

            builder.append(chr(c))
            isDelimiterStart = self.__isDelimiter(
                chr(c),
                ''.join(builder) + ''.join(bufferedReader.lookAhead2(delimLength - 1)),
                pos,
                delim,
                delimLength
            )

            if c == ord(Constants.CR) or c == ord(Constants.LF) or c == ord(escape) or isDelimiterStart:
                if pos > start:
                    self.__append1(''.join(builder[start:pos]), appendable)
                    builder = []
                    pos = -1

                if c == ord(Constants.LF):
                    c = ord('n')
                elif c == ord(Constants.CR):
                    c = ord('r')

                self.__append0(escape, appendable)
                self.__append0(chr(c), appendable)

                if isDelimiterStart:
                    for i in range(1, delimLength):
                        c = bufferedReader.read0()
                        self.__append0(escape, appendable)
                        self.__append0(chr(c), appendable)

                start = pos + 1  # Start on the current char after this one

            pos += 1

        if pos > start:
            self.__append1(''.join(builder[start:pos]), appendable)
    def __printWithEscapes0(self, charSeq: str, appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        start = 0
        pos = 0
        end = len(charSeq)

        delim = list(self.getDelimiterString())
        delimLength = len(delim)
        escape = self.getEscapeCharacter()

        while pos < end:
            c = charSeq[pos]
            isDelimiterStart = self.__isDelimiter(c, charSeq, pos, delim, delimLength)
            if c == Constants.CR or c == Constants.LF or c == escape or isDelimiterStart:
                if pos > start:
                    appendable.write(charSeq[start:pos])
                if c == Constants.LF:
                    c = 'n'
                elif c == Constants.CR:
                    c = 'r'

                appendable.write(escape)
                appendable.write(c)

                if isDelimiterStart:
                    for i in range(1, delimLength):
                        pos += 1
                        c = charSeq[pos]
                        appendable.write(escape)
                        appendable.write(c)

                start = pos + 1  # start on the current char after this one
            pos += 1

        if pos > start:
            appendable.write(charSeq[start:pos])
    def __print5(self, reader: typing.Union[io.TextIOWrapper, io.BufferedReader, io.TextIOBase], out: typing.Union[typing.List, io.TextIOBase], newRecord: bool) -> None:
        if not newRecord:
            self.__append1(self.getDelimiterString(), out)
        if self.isQuoteCharacterSet():
            self.__printWithQuotes1(reader, out)
        elif self.isEscapeCharacterSet():
            self.__printWithEscapes1(reader, out)
        elif isinstance(out, io.TextIOBase):
            IOUtils.copyLarge0(reader, out)
        else:
            IOUtils.copy0(reader, out)
    def __print3(self, object_: typing.Any, value: str, out: typing.Union[typing.List, io.TextIOBase], newRecord: bool) -> None:
        offset = 0
        length = len(value)
        if not newRecord:
            out.write(self.getDelimiterString())
        if object_ is None:
            out.write(value)
        elif self.isQuoteCharacterSet():
            self.__printWithQuotes0(object_, value, out, newRecord)
        elif self.isEscapeCharacterSet():
            self.__printWithEscapes0(value, out)
        else:
            out.write(value[offset:length])
    def __isDelimiter(self, ch: str, charSeq: str, startIndex: int, delimiter: typing.List[str], delimiterLength: int) -> bool:
        if ch != delimiter[0]:
            return False
        length = len(charSeq)
        if startIndex + delimiterLength > length:
            return False
        for i in range(1, delimiterLength):
            if charSeq[startIndex + i] != delimiter[i]:
                return False
        return True
    def __append1(self, csq: str, appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        appendable.append(csq)
    def __append0(self, c: str, appendable: typing.Union[typing.List, io.TextIOBase]) -> None:
        appendable.append(c)
    @staticmethod
    def __isTrimChar1(charSequence: str, pos: int) -> bool:
        return CSVFormat.__isTrimChar0(charSequence[pos])
    @staticmethod
    def __isTrimChar0(ch: str) -> bool:
        return ord(ch) <= ord(Constants.SP)
    @staticmethod
    def __isLineBreak1(c: Optional[str]) -> bool:
        return c is not None and CSVFormat.__isLineBreak0(c)
    @staticmethod
    def __isLineBreak0(c: str) -> bool:
        return c == Constants.LF or c == Constants.CR
    @staticmethod
    def __containsLineBreak(source: str) -> bool:
        return CSVFormat.__contains(source, Constants.CR) or CSVFormat.__contains(source, Constants.LF)
    @staticmethod
    def __contains(source: str, searchCh: str) -> bool:
        if source is None:
            raise ValueError("source cannot be None")
        return searchCh in source
    def trim1(self, value: str) -> str:
        return value.strip() if self.getTrim() else value
    def copy(self) -> CSVFormat:
        return self.builder().build()
class Predefined:

    TDF: Predefined = None

    RFC4180: Predefined = None

    PostgreSQLText: Predefined = None

    PostgreSQLCsv: Predefined = None

    Oracle: Predefined = None

    MySQL: Predefined = None

    MongoDBTsv: Predefined = None

    MongoDBCsv: Predefined = None

    InformixUnloadCsv: Predefined = None

    InformixUnload: Predefined = None

    Excel: Predefined = None

    Default: Predefined = None

    __format: CSVFormat = None

    def getFormat(self) -> CSVFormat:
        return self.__format
    def __init__(self, format_: CSVFormat) -> None:
        self.__format = format_
class Builder:

    __trim: bool = False

    __trailingDelimiter: bool = False

    __skipHeaderRecord: bool = False

    __recordSeparator: str = ''

    __quoteMode: QuoteMode = None

    __quotedNullString: str = ''

    __quoteCharacter: str = ''

    __nullString: str = ''

    __ignoreSurroundingSpaces: bool = False

    __ignoreHeaderCase: bool = False

    __ignoreEmptyLines: bool = False

    __headers: typing.List[typing.List[str]] = None

    __headerComments: typing.List[typing.List[str]] = None

    __escapeCharacter: str = ''

    __duplicateHeaderMode: DuplicateHeaderMode = None

    __delimiter: str = ''

    __commentMarker: str = ''

    __autoFlush: bool = False

    __allowMissingColumnNames: bool = False

    def setAllowDuplicateHeaderNames(self, allowDuplicateHeaderNames: bool) -> Builder:
        self.setDuplicateHeaderMode(
            DuplicateHeaderMode.ALLOW_ALL if allowDuplicateHeaderNames else DuplicateHeaderMode.ALLOW_EMPTY
        )
        return self
    def setTrim(self, trim: bool) -> Builder:
        self.__trim = trim
        return self
    def setTrailingDelimiter(self, trailingDelimiter: bool) -> Builder:
        self.__trailingDelimiter = trailingDelimiter
        return self
    def setSkipHeaderRecord(self, skipHeaderRecord: bool) -> Builder:
        self.__skipHeaderRecord = skipHeaderRecord
        return self
    def setRecordSeparator1(self, recordSeparator: str) -> Builder:
        self.__recordSeparator = recordSeparator
        return self
    def setRecordSeparator0(self, recordSeparator: str) -> Builder:
        self.__recordSeparator = str(recordSeparator)
        return self
    def setQuoteMode(self, quoteMode: QuoteMode) -> Builder:
        self.__quoteMode = quoteMode
        return self
    def setQuote1(self, quoteCharacter: Optional[str]) -> Builder:
        if CSVFormat._CSVFormat__isLineBreak1(quoteCharacter):
            raise ValueError("The quoteChar cannot be a line break")
        self.__quoteCharacter = quoteCharacter
        return self
    def setQuote0(self, quoteCharacter: str) -> Builder:
        self.setQuote1(quoteCharacter)
        return self
    def setNullString(self, nullString: str) -> Builder:
        self.__nullString = nullString
        self.__quotedNullString = f"{self.__quoteCharacter}{nullString}{self.__quoteCharacter}"
        return self
    def setIgnoreSurroundingSpaces(self, ignoreSurroundingSpaces: bool) -> Builder:
        self.__ignoreSurroundingSpaces = ignoreSurroundingSpaces
        return self
    def setIgnoreHeaderCase(self, ignoreHeaderCase: bool) -> Builder:
        self.__ignoreHeaderCase = ignoreHeaderCase
        return self
    def setIgnoreEmptyLines(self, ignoreEmptyLines: bool) -> Builder:
        self.__ignoreEmptyLines = ignoreEmptyLines
        return self
    def setHeaderComments1(self, headerComments: typing.List[str]) -> Builder:
        self.__headerComments = CSVFormat.clone(headerComments)
        return self
    def setHeaderComments0(self, headerComments: typing.List[typing.Any]) -> Builder:
        self.__headerComments = CSVFormat.clone(CSVFormat.toStringArray(headerComments))
        return self
    def setEscape1(self, escapeCharacter: str) -> Builder:
        if CSVFormat._CSVFormat__isLineBreak1(escapeCharacter):
            raise ValueError("The escape character cannot be a line break")
        self.__escapeCharacter = escapeCharacter
        return self
    def setEscape0(self, escapeCharacter: str) -> Builder:
        self.setEscape1(escapeCharacter)
        return self
    def setDuplicateHeaderMode(self, duplicateHeaderMode: DuplicateHeaderMode) -> Builder:
        self.__duplicateHeaderMode = duplicateHeaderMode or ValueError("duplicateHeaderMode cannot be None")
        return self
    def setDelimiter1(self, delimiter: str) -> Builder:
        if '\n' in delimiter or '\r' in delimiter:  # Check for line breaks
            raise ValueError("The delimiter cannot be a line break")
        if not delimiter:  # Check if the delimiter is empty
            raise ValueError("The delimiter cannot be empty")
        self.__delimiter = delimiter  # Set the delimiter
        return self  # Return the current Builder instance
    def setDelimiter0(self, delimiter: str) -> Builder:
        return self.setDelimiter1(str(delimiter))
    def setCommentMarker1(self, commentMarker: str) -> Builder:
        if self.__isLineBreak1(commentMarker):
            raise ValueError("The comment start marker character cannot be a line break")
        self.__commentMarker = commentMarker
        return self
    def setCommentMarker0(self, commentMarker: str) -> Builder:
        self.setCommentMarker1(commentMarker)
        return self
    def setAutoFlush(self, autoFlush: bool) -> Builder:
        self.__autoFlush = autoFlush
        return self
    def setAllowMissingColumnNames(self, allowMissingColumnNames: bool) -> Builder:
        self.__allowMissingColumnNames = allowMissingColumnNames
        return self
    def build(self) -> CSVFormat:
        return CSVFormat(
            1, 
            False, 
            False, 
            None, 
            None, 
            None, 
            False, 
            False, 
            self, 
            None, 
            False, 
            None, 
            None, 
            False, 
            None, 
            None, 
            False, 
            False, 
            None, 
            None
        )
    @staticmethod
    def create1(csvFormat: CSVFormat) -> Builder:
        return Builder(csvFormat)
    @staticmethod
    def create0() -> Builder:
        return Builder(CSVFormat.DEFAULT)
    def __init__(self, csvFormat: CSVFormat) -> None:
        self.__delimiter = csvFormat._CSVFormat__delimiter
        self.__quoteCharacter = csvFormat._CSVFormat__quoteCharacter
        self.__quoteMode = csvFormat._CSVFormat__quoteMode
        self.__commentMarker = csvFormat._CSVFormat__commentMarker
        self.__escapeCharacter = csvFormat._CSVFormat__escapeCharacter
        self.__ignoreSurroundingSpaces = csvFormat._CSVFormat__ignoreSurroundingSpaces
        self.__allowMissingColumnNames = csvFormat._CSVFormat__allowMissingColumnNames
        self.__ignoreEmptyLines = csvFormat._CSVFormat__ignoreEmptyLines
        self.__recordSeparator = csvFormat._CSVFormat__recordSeparator
        self.__nullString = csvFormat._CSVFormat__nullString
        self.__headerComments = csvFormat._CSVFormat__headerComments
        self.__headers = csvFormat._CSVFormat__headers
        self.__skipHeaderRecord = csvFormat._CSVFormat__skipHeaderRecord
        self.__ignoreHeaderCase = csvFormat._CSVFormat__ignoreHeaderCase
        self.__trailingDelimiter = csvFormat._CSVFormat__trailingDelimiter
        self.__trim = csvFormat._CSVFormat__trim
        self.__autoFlush = csvFormat._CSVFormat__autoFlush
        self.__quotedNullString = csvFormat._CSVFormat__quotedNullString
        self.__duplicateHeaderMode = csvFormat._CSVFormat__duplicateHeaderMode


CSVFormat.initialize_fields()
# ---- harness interface wrapper ----

class CSVParseError(Exception):
    pass


class IllegalArgumentException(Exception):
    pass


def _alphatrans_format(config):
    builder = Builder.create1(CSVFormat.DEFAULT)
    if "delimiter" in config:
        builder.setDelimiter1(config["delimiter"])
    if "quote" in config:
        builder.setQuote1(config["quote"])
    if "escape" in config:
        builder.setEscape1(config["escape"])
    if "record_separator" in config:
        builder.setRecordSeparator1(config["record_separator"])
    if "null_string" in config:
        builder.setNullString(config["null_string"])
    if "quote_mode" in config:
        builder.setQuoteMode(QuoteMode[config["quote_mode"]])
    if "ignore_empty_lines" in config:
        builder.setIgnoreEmptyLines(config["ignore_empty_lines"])
    if "ignore_surrounding_spaces" in config:
        builder.setIgnoreSurroundingSpaces(config["ignore_surrounding_spaces"])
    if "trim" in config:
        builder.setTrim(config["trim"])
    return builder.build()


def parse_csv(text, config):
    try:
        return [record.toList() for record in CSVParser.parse4(text, _alphatrans_format(config)).getRecords()]
    except OSError as exc:
        raise CSVParseError(str(exc)) from exc
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc


def print_csv(records, config):
    try:
        out = io.StringIO()
        printer = CSVPrinter(out, _alphatrans_format(config))
        for record in records:
            printer.printRecord1(record)
        return out.getvalue()
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc
