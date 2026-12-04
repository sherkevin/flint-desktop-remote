from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import InventoryDevice

class AccountLoginForm(AuthenticationForm):
    username = forms.CharField(max_length=150, label="账号", widget=forms.TextInput(attrs={"autocomplete":"username"}))
    password = forms.CharField(max_length=256, strip=False, label="密码", widget=forms.PasswordInput(attrs={"autocomplete":"current-password"}))

class RegistrationForm(UserCreationForm):
    invite = forms.CharField(max_length=64, min_length=32, label="邀请码", strip=True, widget=forms.PasswordInput(attrs={"autocomplete":"off"}))
    class Meta:
        model = User
        fields = ("username",)
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields["username"].label = "账号"
        for name, label in [("password1","密码"),("password2","确认密码")]:
            self.fields[name].label = label
            self.fields[name].max_length = 256
            self.fields[name].widget.attrs["maxlength"] = 256

class InventoryForm(forms.ModelForm):
    class Meta:
        model = InventoryDevice
        fields = ["label", "platform"]
        labels = {"label": "设备名称", "platform": "操作系统"}
    def clean_label(self):
        return self.cleaned_data["label"].strip()
