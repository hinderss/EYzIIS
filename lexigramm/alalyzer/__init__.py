from .alalyzer import InflectAnalyzer
from .text_analyzer import TextAnalyzer
from .syntax_analyzer import SyntaxAnalyzer, SemanticAnalyzer

analyzer = InflectAnalyzer(explain_lang='ru')
text_analyzer = TextAnalyzer()
syntax_analyzer = SyntaxAnalyzer(explain_lang='ru')
semantic_analyzer = SemanticAnalyzer(explain_lang='ru')
