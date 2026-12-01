"""Common JUnit study configuration, frozen before candidate scoring."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from migration_lab.csv_context import compact_java
from scripts.alphatrans_matched_sources import CACHE
OUT=ROOT/"evidence/alphatrans-common-junit"
BUILD=CACHE/"common-junit-build"
SOURCES={
 "cli":["Option","Options","OptionValidator","OptionGroup","Util","ParseException","AlreadySelectedException"],
 "csv":[p.stem for p in sorted((CACHE/"java/csv").glob("*.java")) if p.stem!="package-info"],
 "codec":[p.stem for p in sorted((CACHE/"java/codec").glob("*.java"))],
 "validator":["CheckDigit","CheckDigitException","LuhnCheckDigit","ModulusCheckDigit"]}
CONTRACT={
 "cli":"""Expose Python classes Option and Options. Option.Option1(opt,description) constructs an Option. Implement setArgs, hasArgs, setArgName, hasArgName, getValue0, getValue1(index), getValue2(default), addValueForProcessing, getDescription. Options() supports addOption1(opt,hasArg,desc), addOption3(opt,longOpt,hasArg,desc), hasOption(name) and getOption(name). Return Option objects for getOption. Use the prepared Java overload semantics.""",
 "csv":"""Expose parse(text,preset,config) returning all records as lists of strings, and print_record(fields,preset,config) returning the exact serialized record including its terminator. preset is DEFAULT or EXCEL; config may contain quote and escape (single character or None). Preserve all other settings of that preset.""",
 "codec":"""Expose encode(data,lower) returning a hex string for a list of unsigned bytes, and decode(text) returning a list of unsigned bytes. Preserve the Java failure type by raising a Python exception named DecoderException with its Java message.""",
 "validator":"""Expose calculate(code) and isValid(code) for the Luhn singleton. code is a string or None. Preserve Java exception messages and raise CheckDigitException on the corresponding Java exceptions."""}
def prompt(lib):
 return ("Translate the scoped behavior from the following AlphaTrans-prepared Java into a standalone Python module. Use only the standard library. Return code and explanation. "+CONTRACT[lib]+"\n"+
 "\n".join(n+".java\n"+compact_java((CACHE/"java"/lib/(n+".java")).read_text()) for n in SOURCES[lib]))
# One terminal decomposed method per original test; distinct method families across splits.
TESTS={
 "validator":{"LuhnCheckDigitTest":(["testCalculateInvalid","testIsValidTrue"],["testIsValidFalse","testCalculateValid","testMissingCode","testZeroSum"])},
 "codec":{"HexTest":(["testDecodeHexStringEmpty_test0_decomposed","testEncodeHexByteString_ByteArrayBoolean_ToLowerCase_test0_decomposed"],["testEncodeHexByteString_ByteArrayOfZeroes_test1_decomposed","testDecodeHexStringOddCharacters1_test0_decomposed","testEncodeHexByteString_ByteArrayBoolean_ToUpperCase_test0_decomposed"])},
 "cli":{"OptionTest":(["testHasArgs_test10_decomposed"],["testHasArgName_test6_decomposed","testGetValue_test7_decomposed"]),
 "OptionsTest":(["testSimple_test2_decomposed"],["testLong_test2_decomposed","testDuplicateSimple_test3_decomposed","testDuplicateLong_test3_decomposed"])},
 "csv":{"CSVParserTest":(["testIgnoreEmptyLines_test0_decomposed","testParseWithDelimiterWithQuote_test1_decomposed"],["testLineFeedEndings_test0_decomposed","testCarriageReturnEndings_test0_decomposed","testCarriageReturnLineFeedEndings_test0_decomposed","testCSV57_test0_decomposed","testParseWithQuoteWithEscape_test2_decomposed","testParseWithDelimiterWithEscape_test1_decomposed"]),
 "CSVPrinterTest":(["testExcelPrinter1_test0_decomposed"],["testExcelPrinter2_test0_decomposed","testHeaderNotSet_test0_decomposed"])}}
