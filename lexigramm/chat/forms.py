from django import forms

from chat.models import ChatSession


class ChatSummaryForm(forms.ModelForm):
    class Meta:
        model = ChatSession
        fields = ['summary']
        widgets = {
            'summary': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название чата'
            })
        }
        labels = {
            'summary': 'Название чата'
        }