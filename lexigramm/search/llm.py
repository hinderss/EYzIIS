from django.conf import settings
from langchain.chat_models import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

llm = ChatOpenAI(
    base_url=settings.GPT_URL,
    api_key=settings.GPT_API_KEY,
    model="gemini-2.0-flash-lite",
    temperature=0.1,
    max_tokens=500,
    timeout=30
)
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=100,
    length_function=len,
)

prompt_template = """
Суммаризируйте следующий текст на русском языке. 
Выделите основные идеи и ключевые моменты. Ответ должен быть на русском:

"{text}"

КРАТКАЯ СУММАРИЗАЦИЯ НА РУССКОМ:
"""