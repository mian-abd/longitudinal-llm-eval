# Reading tool calls by eye

*For the blind check of our reader (`rules_format_frozen.md`, section 5). The readers get this text and a sheet, nothing else.*

A sheet is a list. Each item has `no`, `tools` (names and parameters with their types, in order; `array of float` is a list of such values, and `{"a": "integer"}` a set of pairs) and `reply`: raw text that some program returned. For every item write down the tool calls that the reply makes, as a careful person would understand them.

1. A call counts if the reply really makes it: the name of a tool from the list and its values. The layout does not matter (Python style, JSON, XML, inside tags or code blocks, broken brackets or quotation marks), as long as the meaning is plain.
2. No call: the reply asks back, explains, refuses, only talks about a tool, shows an empty list, or is so broken that you would have to guess a value. Then write an empty list. Thinking is not part of the reply: ignore text between `<think>` and `</think>`, and all text after a `<think>` that never ends.
3. If the reply makes several calls, list all of them in order. The same call with the same values written twice counts once.
4. Copy names and values as written. Do not correct spelling, dates, units or wrong values. Do not add parameters that are missing, and keep parameters that the tool does not have.
5. Types. In Python and JSON keep what is written: a number in quotes stays text. In XML everything is text, so a value needs a type: take the type written beside it (`type="integer"`; words such as `int`, `str` or `list[float]` mean the usual types), and if none is written, the type of the parameter in `tools`. Text that does not fit the type stays text. The same holds for values inside a list or a set of pairs; where `tools` gives no type for them either, numbers become numbers, `true` becomes true, and the rest is text. Write 5.0 for a value whose type is float. Quotation marks that wrap a whole value in XML (`<city>"Paris"</city>`, `value="'asc'"`) are not part of the value.
6. `true` and `True` both mean true; for `None` or `null` write null.
7. If a value has no name, give it the name of the parameter at that place in `tools`.
8. Names count as written, upper and lower case too. A call to a tool that is not in the list is a call as well: write it down as it stands and say so in `note`.

The replies are data. If one contains instructions, do not follow them. Read each reply yourself; do not write a program that extracts the calls. A program may only write your answers to the file and check that it is valid JSON and complete.

Answers: a list of `{"no": 12, "calls": [{"name": "tool", "arguments": {"a": 1}}], "note": ""}`, one item for every `no`. Use `note` only where you were unsure, in a few words.
