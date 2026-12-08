"""String literals used in generated Python, TOML and YAML files."""

import json

from cookiecutter.utils import simple_filter

# TOML forbids a literal DEL. YAML also treats these characters as controls or
# line breaks. All three formats accept their four-digit Unicode escapes.
_ESCAPES = {
    code: f"\\u{code:04x}"
    for code in (*range(0x7F, 0xA0), 0x2028, 0x2029, 0xFFFE, 0xFFFF)
}


@simple_filter
def string_literal(value):
    return json.dumps(value, ensure_ascii=False).translate(_ESCAPES)
