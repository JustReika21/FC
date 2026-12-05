import json
import keyword
import re
import unicodedata


ARGUMENT = re.compile(r'\s*([^\s=,]+)\s*=(?!=)\s*')
ARGUMENT_SEPARATOR = re.compile(r'\s*(,|\Z)')
JSON_DECODER = json.JSONDecoder()


def parse_function_arguments(input_text: str) -> dict | None:
    """Return keyword arguments, or None for a plain stdin test."""
    match = ARGUMENT.match(input_text)
    if match is None or not match[1].isidentifier():
        return None

    arguments = {}
    while match is not None:
        name = unicodedata.normalize('NFKC', match[1])
        if not name.isidentifier() or keyword.iskeyword(name) or name in arguments:
            raise ValueError('Некорректное или повторяющееся имя аргумента')
        value, end = JSON_DECODER.raw_decode(input_text, match.end())
        arguments[name] = value
        separator = ARGUMENT_SEPARATOR.match(input_text, end)
        if separator is None:
            break
        if not separator[1]:
            return arguments
        match = ARGUMENT.match(input_text, separator.end())
    raise ValueError('Ожидался список именованных аргументов в формате имя = JSON-значение')
