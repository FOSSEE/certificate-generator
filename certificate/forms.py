from django import forms
from certificate.models import FeedBack, Intern2021
import datetime

class FeedBackForm(forms.Form):
    name = forms.CharField(max_length=30)
    email = forms.EmailField()
    #phone = forms.CharField(max_length=15, required=False)
    #organisation = forms.CharField(max_length=30)
    #department = forms.CharField\
    #            (max_length=64)
    #role = forms.CharField\
    #    (max_length=64)
    #address = forms.CharField(max_length=256, widget=forms.Textarea(attrs={'rows':1}))
    #city = forms.CharField(max_length=30)
    #pincode_number = forms.CharField\
    #            (max_length=30, required=False)
    #state = forms.CharField\
    #            (max_length=128)

email_subject_choice = [
('Certificate not Awarded','Certificate not Awarded'),
('Change in Name','Change in Name'),
('Issue with Workshop Date','Issue with Workshop Date'),
('Invalid Email Address','Invalid Email Address'),
('Others','Others')]
ws_type_choice = [
('iscp','Introduction to Scientific Computing using Python(ISCP)'),
('2day','Advanced Python'),
('3day','Basic Programming using Python'),
('sel','Self Learning(Basics of Python)')]

class ContactForm(forms.Form):
    name = forms.CharField(label= 'Full Name',max_length=30)
    email = forms.EmailField()
    date = forms.DateField(label="Workshop Date",initial=datetime.date.today)
    category = forms.CharField(widget=forms.Select(choices=ws_type_choice))
    subject = forms.CharField(widget=forms.Select(choices=email_subject_choice))
    message = forms.CharField(label='Message',widget=forms.Textarea)
    
class InternForm(forms.ModelForm):
    class Meta:
        model = Intern2021
        fields = ['name', 'institute', 'email', 'title', 'mode', 'mode_def',
                  'start_date','end_date']


python_ws_type_choice = [
    ('iscp', 'ISCP 1 day workshop (PWS)'),
    ('basic', 'Basic Programming using Python (P3W)'),
    ('advanced', 'Advanced Python (P2W)')]


def _date_widget():
    # Native browser date picker; submits YYYY-MM-DD
    return forms.DateInput(format='%Y-%m-%d',
                           attrs={'type': 'date', 'class': 'form-control'})


def _text_widget(placeholder=''):
    return forms.TextInput(attrs={'class': 'form-control',
                                  'placeholder': placeholder})


def _select_widget():
    return forms.Select(attrs={'class': 'form-control'})


class PythonWorkshopUploadForm(forms.Form):
    """Quiz export CSV for a basic or advanced Python workshop."""
    workshop = forms.ChoiceField(label='Workshop', choices=python_ws_type_choice,
                                 widget=_select_widget())
    college = forms.CharField(label='Institute / College', max_length=200,
                              widget=_text_widget('e.g. ABC Institute of Technology'))
    ws_date = forms.DateField(label='Workshop date', widget=_date_widget(),
                              input_formats=['%Y-%m-%d'])
    csv_file = forms.FileField(label='Participants CSV',
                               widget=forms.ClearableFileInput(
                                   attrs={'accept': '.csv'}))
    preview = forms.BooleanField(label='Preview only (do not save)',
                                 required=False)

    def clean_csv_file(self):
        f = self.cleaned_data['csv_file']
        if not f.name.lower().endswith('.csv'):
            raise forms.ValidationError('Upload a .csv file.')
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError('The file is larger than 5 MB.')
        return f


class PythonWorkshopCoordinatorForm(forms.Form):
    """Coordinators are added by hand; they get grade 'xx' ('XX' for ISCP)."""
    workshop = forms.ChoiceField(label='Workshop', choices=python_ws_type_choice,
                                 widget=_select_widget())
    name = forms.CharField(label='Full name', max_length=300,
                           widget=_text_widget())
    # TextInput with type=email: forms.EmailInput needs Django 1.6+
    email = forms.EmailField(widget=forms.TextInput(
        attrs={'type': 'email', 'class': 'form-control',
               'placeholder': 'name@example.com'}))
    college = forms.CharField(label='Institute / College', max_length=200,
                              widget=_text_widget('e.g. ABC Institute of Technology'))
    ws_date = forms.DateField(label='Workshop date', widget=_date_widget(),
                              input_formats=['%Y-%m-%d'])
