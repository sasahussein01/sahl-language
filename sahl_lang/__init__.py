"""سهل (Sahl) — لغة برمجة عربية مصرية تبني تطبيقات أندرويد حقيقية.

الحزمة مقسمة لوحدات: errors/keywords/lexer/parser/ast_utils/semantic/
builtins/stdlib_registry/interpreter/codegen/project/scaffolder/cli.
"""
__version__ = "0.7.0"
VERSION = __version__

from .errors import SahlError
from .interpreter import Interpreter
from .keywords import KEYWORDS
from .lexer import Token, tokenize
from .parser import Parser

__all__ = ["VERSION", "__version__", "SahlError", "Interpreter", "Parser",
           "Token", "tokenize", "KEYWORDS"]
