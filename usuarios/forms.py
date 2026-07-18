from django.contrib.auth.forms import AuthenticationForm
from django.forms import PasswordInput, TextInput


class LoginForm(AuthenticationForm):
    username = TextInput(attrs={"class": "form-control", "autofocus": True})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "form-control"})
        self.fields["password"].widget = PasswordInput(attrs={"class": "form-control"})
