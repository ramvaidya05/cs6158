# Java-to-Python gaps found by cross-language state comparison

Each item below caused a measured disagreement between Java and Python values in
the state-comparison study (`state_study/RESULTS.md`, RQ2). Preserve the Java
behavior in each case.

1. **Strings are UTF-16 in Java.** `String.length()`, `charAt`, and iteration over
   a `char[]` work on UTF-16 code units. A supplementary character such as `𝟙`
   is two Java chars (a surrogate pair) but one Python character. When the Java
   code loops over chars, loop over UTF-16 code units in Python
   (`s.encode("utf-16-le", "surrogatepass")`), not over Python characters.
2. **`String.trim()` is not `str.strip()`.** `trim()` removes only characters
   `<= ' '` (U+0000–U+0020) at both ends. `str.strip()` also removes Unicode
   whitespace such as U+00A0, so `"   "` is blank in Python but not in Java.
3. **`Character.isDigit` / `Character.digit` use Java's Unicode tables.** Python's
   `str.isdigit()` also accepts superscripts such as `²`. Use the Java
   definition (decimal digits, category Nd), and avoid `unicodedata` functions
   that the GraalPy runtime may lack.
4. **Java `byte` is signed** (-128..127); Python `bytes` values are 0..255.
   Mask with `& 0xFF` where Java relies on sign extension.
5. **Java `int`/`long` overflow wraps; Python integers do not.** Emulate
   wrap-around where the Java arithmetic can overflow.
6. **`null` versus empty.** Keep Java's distinction between `null` and an empty
   string or collection. Return `None` exactly where Java returns `null`. Never
   test for null with `if not x:`, because that also rejects `""`, `[]` and `0`.
7. **Overloads.** Java overloads that delegate to each other (`parse(a, b)` calls
   `parse(a, b, null)`) become one Python method with default arguments. Do not
   let the default-argument version recurse on `None`.
8. **Lazy fields and object state.** Java often creates fields on first use and
   keeps per-call state on the receiver (for example, a parser's current command
   line). Keep the same object-state transitions, because later calls observe
   them.
9. **Exceptions.** Map the Java exception to the specified Python exception.
   A Python `IndexError`, `KeyError`, `TypeError` or `AttributeError` escaping
   from translated code is almost always a translation bug, not the Java
   behavior.
10. **Messages are behavior too.** Build exception messages the way Java does.
    For example, format collections as Java's `toString()` would, not as
    Python's `repr()`.
