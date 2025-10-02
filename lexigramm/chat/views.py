import json
import uuid

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import UpdateView
from langchain_community.chat_models import ChatOpenAI
from langchain_community.llms.ollama import Ollama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from chat.forms import ChatSummaryForm
from chat.models import ChatSession, ChatMessage
from chat.utils import short_summary
from syntax.forms import WordForm, SearchForm

from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationChain

user_sessions = {}
active_sessions = {}

llm = ChatOpenAI(
    base_url=settings.GPT_URL,
    api_key=settings.GPT_API_KEY,
    model="gemini-2.0-flash-lite",
)


@csrf_exempt
def chat_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('prompt', '').strip()
            session_id = data.get('session_id')

            prompt = ChatPromptTemplate.from_messages([
                ("system", """
                You are a concise English Literature assistant. Provide focused, brief answers while maintaining expertise.

                Key requirements:
                1. Strictly keep responses under 1024 tokens (including chat history)
                2. Always prioritize brevity - answers should be 1-3 short paragraphs max
                3. Use clear, direct language without unnecessary elaboration
                4. For complex topics, offer key points first, then ask if user wants details
                5. When referencing chat history, summarize briefly instead of quoting verbatim

                Topics to cover briefly:
                - Authors/works: Direct analysis only
                - Literary concepts: Simple definitions with 1-2 examples
                - Comparisons: Focus on key differences/similarities
                - Recommendations: 1-3 options with short justification

                If question is too broad, ask user to narrow focus before answering.
                """),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}"),
            ])

            if session_id and session_id in active_sessions:
                conversation = active_sessions[session_id]
                chat_session = ChatSession.objects.get(session_key=session_id)
            else:
                session_id = uuid.uuid4()
                chat_session, created = ChatSession.objects.get_or_create(
                    session_key=session_id,
                    defaults={'session_key': session_id}
                )

                memory = ConversationBufferMemory(
                    memory_key="history",
                    return_messages=True,
                    input_key="input"
                )

                messages = chat_session.messages.all().order_by('created_at')
                for msg in messages:
                    if msg.is_user:
                        memory.chat_memory.add_user_message(msg.message)
                    else:
                        memory.chat_memory.add_ai_message(msg.message)

                conversation = ConversationChain(
                    llm=llm,
                    memory=memory,
                    prompt=prompt,
                    input_key="input",
                    verbose=False
                )
                active_sessions[session_id] = conversation

            ChatMessage.objects.create(
                session=chat_session,
                message=user_message,
                is_user=True
            )

            response = conversation.invoke({"input": user_message})
            bot_response = response['response']

            ChatMessage.objects.create(
                session=chat_session,
                message=bot_response,
                is_user=False
            )

            if ChatMessage.objects.filter(session=chat_session).count() == 2:
                summary = short_summary(
                    f"{user_message}. {bot_response}"
                )
                ChatSession.objects.filter(session_key=session_id).update(summary=summary)

            return JsonResponse({
                'response': bot_response,
                'session_id': session_id,
                'status': 'success'
            })

        except ChatSession.DoesNotExist:
            return JsonResponse({'error': 'Сессия не найдена'}, status=404)
        except Exception as e:
            # raise e
            return JsonResponse({
                'response': "Извините, произошла ошибка. Пожалуйста, попробуйте еще раз.",
                'status': 'error'
            }, status=500)

    return JsonResponse({'error': 'Метод не разрешен'}, status=405)


def chat_history(request, session_key):
    try:
        session = ChatSession.objects.get(session_key=session_key)
        messages = session.messages.all().order_by('created_at')

        history = [{
            'message': msg.message,
            'is_user': msg.is_user,
            'time': msg.created_at.strftime("%H:%M")
        } for msg in messages]

        return JsonResponse({
            'history': history,
            'status': 'success'
        })
    except ChatSession.DoesNotExist:
        return JsonResponse({'error': 'Chat session not found'}, status=404)


def index(request, session_key=None):
    if not request.session.session_key:
        request.session.create()

    chat_history = (
        ChatSession.objects
        # .filter(session_key=request.session.session_key)
        .all()
        .order_by('-updated_at')
    )

    chat_history_data = []
    for chat in chat_history:
        last_message = chat.messages.order_by('-created_at').first()
        chat_history_data.append({
            'session_id': chat.session_key,
            'title': chat.summary if chat.summary else f"Чат от {chat.created_at.strftime('%d.%m.%Y')}",
            'last_message': last_message.message if last_message else 'Нет сообщений',
            'last_activity': chat.updated_at,
        })

    return render(
        request,
        "chat_index.html",
        {
            'chat_history': chat_history_data,
            # "files": files,
            "form": WordForm(),
            "search": SearchForm()
        }
    )


class ChatSummaryEditView(UpdateView):
    model = ChatSession
    form_class = ChatSummaryForm
    template_name = 'edit_summary.html'
    context_object_name = 'chat_session'
    slug_field = 'session_key'
    slug_url_kwarg = 'session_key'

    def get_success_url(self):
        return reverse_lazy('chat_session', kwargs={'session_key': self.object.session_key})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_word'] = WordForm()
        context['form_search'] = SearchForm()
        return context
