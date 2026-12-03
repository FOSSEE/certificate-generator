from __future__ import unicode_literals
import subprocess
import os
from string import Template
import hashlib
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.shortcuts import render_to_response, redirect
from django.template import RequestContext
from certificate.forms import FeedBackForm, ContactForm, InternForm,\
    PythonWorkshopUploadForm, PythonWorkshopCoordinatorForm
from certificate import python_ws_upload
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from collections import OrderedDict
from django.core.mail import EmailMultiAlternatives
from django.views.decorators.csrf import csrf_exempt
import calendar
from datetime import datetime
from django.http import HttpResponseRedirect
from django.contrib import messages
import json
import urllib
import urllib2
from django.conf import settings
import sending_emails
from certificate.models import Python_Workshop,\
Python_Workshop_BPPy, OpenModelica_WS, Drupal_WS,\
Osdag_WS, Scipy_TA_2016, Scipy_participant_2016,\
Scipy_speaker_2016, Scipy_workshop_2016, eSim_WS,\
Internship_participant, Internship16_participant,\
Scilab_participant, Certificate, Event, Scilab_speaker,\
Scilab_workshop, Question, Answer, FeedBack,\
Scipy_participant, Scipy_speaker, Drupal_camp,\
Tbc_freeeda, Dwsim_participant, Scilab_arduino,\
Esim_faculty, Scipy_participant_2015,\
Scipy_speaker_2015, OpenFOAM_Symposium_participant_2016,\
OpenFOAM_Symposium_speaker_2016, Scipy_2017, NCCPS_2018,\
Scipy_2018,Python_Workshop_adv, Scilab_Workshop_2019, Fellow2019, Osdag2019,\
Pymain, Esimcoord, Linuxcoord, ScilabSupport, PythonSupport, EqFellow2019,\
Scipy_2019, LinuxSupport, AnimationParticipant, AnimationWorkshop, EsimSupport,\
RSupport, FOSSWorkshopTest, Wintership, FDP, AnimationInternship, \
AnimationContribution, Fellow2020, PythonCertification, months, years, \
CertificateUser, ScilabHackathon, CPPSupport, RAppre, SciPyAll, SupportAll, \
ComplexFluids, SynfigHackathon, Mapathon, EsimMarathon, EsimMarathon2022, \
Intern2021, Fellow2021, MixedSignal, PythonHackathon, OpenSourceWorkshop, \
Mapathon2023, AllIndiaAnimation, OpenfoamHackathon, Arduino, Vit, Nfdp, Ffdp, \
Gisfellow, Animate, ArduinoWorkshop, Iot, Scsh, Hackathon2025
from django.core.urlresolvers import reverse  # Django 1.8
import io
import zipfile
from django.http import HttpResponse

import csv

# Create your views here.


def index(request):
    return render_to_response('index.html')


def download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/certificate_template/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = request.POST.get('workshop', None)
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Scilab_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('download.html', context,
                                          context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = Scilab_speaker.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scilab_speaker.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('download.html', context,
                                          context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('download.html', context,
                                          context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        elif type == 'W':
            if workshop:
                user = Scilab_workshop.objects.filter(email=email,
                                                      workshops=workshop)
                if user:
                    user = [user[0]]
            else:
                user = Scilab_workshop.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('download.html', context,
                                          context_instance=ci)
            if len(user) > 1:
                context['workshops'] = user
                context['v'] = 'workshop'
                return render_to_response('download.html', context,
                                          context_instance=ci)
            else:
                user = user[0]
                workshop = user.workshops
        name = user.name
        purpose = user.purpose
        year = '14'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        qrcode = 'NAME: {0}; SERIAL-NO: {1}; '.format(name, serial_no)
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email,
                                               serial_no=serial_no)
            certificate = create_certificate(certificate_path,
                                             name, qrcode, type, paper,
                                             workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            certificate = create_certificate(certificate_path,
                                             name, qrcode, type, paper,
                                             workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no,
                                            counter=1, workshop=workshop,
                                            paper=paper)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('download.html', context, ci)
    context['message'] = ''
    return render_to_response('download.html', context, ci)


def verification(serial, _type):
    context = {}
    if _type == 'key':
        try:
            certificate = Certificate.objects.get(short_key=serial)
            name = certificate.name
            paper = certificate.paper
            workshop = certificate.workshop
            serial_no = certificate.serial_no
            certificate.verified += 1
            certificate.save()
            purpose, year, type = _get_detail(serial_no)
            if purpose == 'SciPy India 2017':
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', '29 - 30 November'),
                              ('Year', year)
                              ]

            elif purpose == 'SciPy India 2018':
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', '21 - 22 December'),
                              ('Year', year)
                              ]
                if not type == 'P':
                    detail_list.append(('Paper', paper))

                detail = OrderedDict(detail_list)
                context['serial_key'] = True
                context['detail'] = detail
                return context
            elif purpose == 'SciPy India 2019':
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', '29 - 30 November'),
                              ('Year', year)
                              ]
                if not type == 'P':
                    detail_list.append(('Paper', paper))

                detail = OrderedDict(detail_list)
                context['serial_key'] = True
                context['detail'] = detail
                return context
            elif purpose == 'SciPy India':
                if year == '2021':
                    date = '21 and 22 January'
                elif year == '2020':
                    date = '19 and 20 December'
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', date),
                              ('Year', year),
                              ('Organiser', 'FOSSEE')
                              ]
                if not type == 'P':
                    if type == 'W':
                        detail_list.append(('Role', 'Conducted Workshop'))
                        detail_list.append(('Workshop', paper))
                    if type == 'A':
                        detail_list.append(('Role', 'Speaker'))
                        detail_list.append(('Paper', paper))

                detail = OrderedDict(detail_list)
                context['serial_key'] = True
                context['detail'] = detail
                return context
            elif purpose == 'Complex Fluids Symposium':
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', '10 and 12 December'),
                              ('Year', year),
                              ('Organiser', 'IIT Bombay and the Indian Society of Rheology')
                              ]
                if not type == 'P':
                    if type == 'O':
                        detail_list.append(('Role', 'Presented a Poster'))
                        detail_list.append(('Title', paper))
                    if type == 'A':
                        detail_list.append(('Role', 'Presented a Talk'))
                        detail_list.append(('Title', paper))

                detail = OrderedDict(detail_list)
                context['serial_key'] = True
                context['detail'] = detail
                return context

            elif purpose == 'NCCPS 2018 Conference':
                detail_list = [
                              ('Name', name), ('Event', purpose),
                              ('Days', '26 November'),
                              ('Year', year)
                              ]
                if not type == 'P':
                    detail_list.append(('Paper', paper))

                detail = OrderedDict(detail_list)
                context['serial_key'] = True
                context['detail'] = detail
                return context
            if type == 'P':
                if purpose == 'DWSIM Workshop':
                    dwsim_user = Dwsim_participant.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                         ('Name', name),
                                         ('Event', purpose),
                                         ('Days', '29 - 30 May'),
                                         ('Year', year)
                                         ])
                elif purpose == 'Osdag Workshop 2019, IIT Bombay':
                    user = Osdag2019.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                         ('Name', name),
                                         ('Event', purpose),
                                         ('Year', year)
                                         ])
                elif purpose == 'Python Course Certificate':
                    certifications = PythonCertification.objects.filter(email=certificate.email)
                    certification = certifications.reverse()[0]
                    name = certification.name
                    institute = certification.institute
                    course = 'Basic Programming using Python'
                    offered_by = 'FOSSEE project, IIT Bombay'
                    detail = OrderedDict([('Name', name),
                                          ('Institute', institute),
                                          ('Course', course),
                                          ('Month(s)', str(', '.join(certifications.values_list('month', flat=True)))),
                                          ('Year(s)', ', '.join(map(str,certifications.values_list('year', flat=True)))),
                                          ('Grade(s)', str(', '.join(certifications.values_list('grade', flat=True)))),
                                          ('Offered by', offered_by)])
                elif purpose == 'FDP 2020, FOSSEE':
                    fdp_detail = FDP.objects.get(email=certificate.email)
                    event = "One Day Online Faculty Development Programme on \
                    Free and Open Source Tools for Education and Research"
                    organiser = 'BIT Sindri, Dhanbad and FOSSEE, IIT Bombay'
                    detail = OrderedDict([('Name', name),
                                          ('institute', fdp_detail.institute),
                                          ('Event', event),
                                          ('Date', '07 July 2020'),
                                          ('organiser', organiser)])
                elif purpose == 'OpenFOAM 2020, FOSSEE':
                    user = CertificateUser.objects.get(
                            email=certificate.email, purpose='OFM')
                    event = "Spoken Tutorial Based Pilot Workshop \
                    on Basic Level in OpenFOAM Version 7"
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Date', '26 July 2020')])
                elif purpose == 'R Workshop 2020':
                    user = RAppre.objects.get(
                            email=certificate.email, purpose='RAP')
                    event = "R Workshop 2020"
                    detail = OrderedDict([('Name', name),
                                          ('institute', user.institute),
                                          ('Event', event),
                                          ('Date', user.date)])
                elif purpose == 'Scilab Toolbox Hackathon 2020':
                    user = ScilabHackathon.objects.get(
                            email=certificate.email, purpose='SCH')
                    if user.ctype == 'champ':
                        ctype = 'Champion'
                    if user.ctype == 'conso':
                        ctype = 'Consolation'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Interfaced', user.interfaced),
                                          ('Team Id', user.team),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Time', 'June-July 2020')])
                elif purpose == 'Synfig Animation Hackathon 2020':
                    user = SynfigHackathon.objects.filter(
                            email=certificate.email, purpose='SYH')
                    user = user[0]
                    if user.ctype == 'champ':
                        ctype = 'Champion'
                    if user.ctype == 'conso':
                        ctype = 'Consolation'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    if user.ctype == 'recog':
                        ctype = 'Recognition'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Team Id', user.team),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Time', '25 Nov and 15 Dec 2020')])
                    if user.ctype == 'champ':
                        detail.update([('Winner', '{0} prize'.format(user.position))])
                elif purpose == 'scsh':
                    event = 'Scilab Case Study Hackathon 2025'
                    user = Scsh.objects.filter(
                            email=certificate.email, purpose='SCS')
                    user = user[0]
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Type', '{0} Certificate'.format(user.ctype)),
                                          ('Time', 'December 2024 - February 2025')])
                    if user.ctype == 'Achievement':
                        detail.update([('Winner', '{0} prize'.format(user.place))])
                elif purpose == 'OpenFOAM Hackathon 2023':
                    user = OpenfoamHackathon.objects.filter(
                            email=certificate.email, purpose='OFH')
                    user = user[0]
                    if user.ctype == 'champ':
                        ctype = 'Champion'
                    if user.ctype == 'conso':
                        ctype = 'Consolation'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    if user.ctype == 'recog':
                        ctype = 'Recognition'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Institute', user.institute.title()),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Time', '12 Nov and 27 Nov 2023'),
                                          ('Mentor', user.mentor),
                                          ('Work available at',
                                           '<a href="https://cfd.fossee.in/cfd-hackathon/completed-case-studies" '\
                                           'target="_blank" rel="noopener noreferrer" >https://cfd.fossee.in/cfd-hackathon/completed-case-studies</a>')])
                    if user.ctype == 'champ':
                        detail.update([('Winner', '{0} prize'.format(user.position))])
                elif purpose == 'Python Hackathon 2022':
                    user = PythonHackathon.objects.filter(
                            email=certificate.email, purpose='PYH')
                    user = user[0]
                    if user.ctype == 'champ':
                        ctype = 'Champion(Winner)'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Duration', 'May-June 2022 (3 weeks)')])
                elif purpose == 'eSim Marathon 2022':
                    user = EsimMarathon2022.objects.filter(
                            email=certificate.email, purpose='EM2')
                    user = user[0]
                    if user.ctype == 'O':
                        ctype = 'Outstanding'
                    if user.ctype == 'V':
                        ctype = 'Very Good'
                    if user.ctype == 'G':
                        ctype = 'Good'
                    if user.ctype == 'E':
                        ctype = 'Excellent'
                    if user.ctype == 'M':
                        ctype = 'Mentoring'
                    event = 'Ciruit Design and Simulation using eSim'
                    detail = OrderedDict([('Name', name),
                                          ('College', user.college),
                                          ('Event', event),
                                          ('Ciruit', user.circuit),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'For 3 weeks in the month of February-March 2022')])
                elif purpose == 'eSim Marathon 2025':
                    user = EsimMarathon2022.objects.filter(
                            email=certificate.email, purpose='EM5')
                    user = user[0]
                    if user.ctype == 'O':
                        ctype = 'Outstanding'
                    if user.ctype == 'V':
                        ctype = 'Very Good'
                    if user.ctype == 'G':
                        ctype = 'Good'
                    if user.ctype == 'E':
                        ctype = 'Excellent'
                    if user.ctype == 'M':
                        ctype = 'Mentoring'
                    event = 'eSim Marathon Ciruit Design and Simulation with IHP SG13G2'
                    detail = OrderedDict([('Name', name),
                                          ('College', user.college),
                                          ('Event', event),
                                          ('Ciruit', user.circuit),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'From September-October 2025')])
                elif purpose == 'IIT Bombay Mapathon 2023':
                    user = Mapathon2023.objects.filter(email=certificate.email, purpose='MP3')
                    user = user[0]
                    if user.ctype == 'C':
                        ctype = 'Champion'
                    if user.ctype == 'W':
                        ctype = 'Winner'
                    if user.ctype == 'P':
                        ctype = 'Praticipant'
                    if user.ctype == 'S':
                        ctype = 'Mentorship'
                    if user.ctype == 'M':
                        ctype = 'Mentoring'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Team', user.team),
                                          ('Event', event),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'February 22 to May 06, 2023')])
                elif purpose == 'MP4':
                    user = Mapathon2023.objects.filter(email=certificate.email, purpose='MP4')
                    user = user[0]
                    if user.ctype == 'C':
                        ctype = 'Champion'
                    if user.ctype == 'W':
                        ctype = 'Winner'
                    if user.ctype == 'P':
                        ctype = 'Praticipant'
                    event = 'IIT Bombay FOSSEE Geospatial Mapathon 2024'
                    detail = OrderedDict([('Name', name),
                                          ('Team', user.team.title()),
                                          ('Event', event),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'April 15 to October 15, 2024')])
                elif purpose == 'MP5':
                    user = Mapathon2023.objects.filter(email=certificate.email, purpose='MP5')
                    user = user[0]
                    if user.ctype == 'C':
                        ctype = 'Champion'
                    if user.ctype == 'W':
                        ctype = 'Winner'
                    if user.ctype == 'P':
                        ctype = 'Praticipant'
                    if user.ctype == 'M':
                        ctype = 'Mentor'
                    event = 'IIT Bombay FOSSEE-AII Geospatial Mapathon 2025'
                    detail = OrderedDict([('Name', name),
                                          ('Mapathon id', user.team.title()),
                                          ('Institute', user.institute),
                                          ('Event', event),
                                          ('Performance/Role', '{0}'.format(ctype)),
                                          ('Duration', 'March 15 to July 20, 2025')])
                elif purpose == 'HK5':
                    user = Hackathon2025.objects.filter(email=certificate.email, purpose='HK5')
                    user = user[0]
                    if user.ctype == 'C':
                        ctype = 'Champion'
                    if user.ctype == 'W':
                        ctype = 'Winner'
                    if user.ctype == 'P':
                        ctype = 'Praticipant'
                    if user.ctype == 'M':
                        ctype = 'Mentor'
                    event = 'National Medical GIS Hackathon 2025 (Edition 01: One Health)'
                    detail = OrderedDict([('Name', name),
                                          ('Hackathon id', user.team.title()),
                                          ('Institute', user.institute),
                                          ('Event', event),
                                          ('Performance/Role', '{0}'.format(ctype)),
                                          ('Duration', 'February 15 to July 20, 2025')])
                elif purpose == 'All India 2D Animation Hackathon 2023':
                    user = AllIndiaAnimation.objects.filter(email=certificate.email, purpose='AIA')
                    user = user[0]
                    if user.ctype == 'W1':
                        ctype = '1st Prize'
                    if user.ctype == 'W2':
                        ctype = '2nd Prize'
                    if user.ctype == 'W3':
                        ctype = '3rd Prize'
                    if user.ctype == 'P':
                        ctype = 'Praticipant'
                    event = purpose
                    detail = OrderedDict([('Name', name),
                                          ('Team', user.team),
                                          ('Event', event),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'February 5 to February 25, 2023')])
                elif purpose == 'Mixed Signal Marathon 2022':
                    event = "Mixed Signal SoC design Marathon using eSim & SKY130"
                    user = MixedSignal.objects.filter(
                            email=certificate.email, purpose='MSM', year='2022')
                    user = user[0]
                    ctype = user.ctype
                    detail = OrderedDict([('Name', user.name),
                                          ('College', user.college),
                                          ('Event', event),
                                          ('Ciruit', user.circuit),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'For 3 weeks in the month of September-October 2022')])
                elif purpose == 'OSW':
                    event = "Open Source Technologies Workshop"
                    user = OpenSourceWorkshop.objects.filter(email=certificate.email, purpose='OSW')
                    user = user[0]
                    detail = OrderedDict([('Name', user.name),
                                          ('College', user.institute),
                                          ('Event', event),
                                          ('Date', '20 December 2022')])
                elif purpose == 'IOT':
                    user = Iot.objects.filter(
                            roll_no=certificate.email, purpose='IOT')
                    user = user[0]
                    if user.status == 'C':
                        status = 'Champion'
                    elif user.status == 'W':
                        status = 'Winner'
                    else:
                        status = 'Participant'
                    event = 'National Level Open Hardware IoT Geospatial Hackathon 2024'
                    detail = OrderedDict([('Name', name),
                                          ('College', user.institute),
                                          ('Event', event),
                                          ('Performance', status)])
                elif purpose == 'eSim Marathon 2021':
                    user = EsimMarathon.objects.filter(
                            email=certificate.email, purpose='EMC')
                    user = user[0]
                    if user.ctype == 'O':
                        ctype = 'Outstanding'
                    if user.ctype == 'V':
                        ctype = 'Very Good'
                    if user.ctype == 'G':
                        ctype = 'Good'
                    if user.ctype == 'E':
                        ctype = 'Excellent'
                    if user.ctype == 'M':
                        ctype = 'Mentoring'
                    event = 'Ciruit Design and Simulation using eSim'
                    detail = OrderedDict([('Name', name),
                                          ('College', user.college),
                                          ('Event', event),
                                          ('Ciruit', user.circuit),
                                          ('Performance', '{0}'.format(ctype)),
                                          ('Duration', 'For 2 weeks in the month of June 2021')])
                elif purpose == 'Mapathon 2020':
                    user = Mapathon.objects.filter(
                            email=certificate.email, purpose='MAP')
                    user = user[0]
                    if user.ctype == 'champ':
                        ctype = 'Champion'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    if user.ctype == 'recog':
                        ctype = 'Recognition'
                    if user.ctype == 'ment':
                        ctype = 'Mentor'
                    event = 'IITB-ISRO-AICTE Mapathon 2020'
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Team Id', user.team),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Duration', '7 Dec. to 22 Dec. 2020')])
                elif purpose == 'Mapathon 2022':
                    user = Mapathon.objects.filter(
                            email=certificate.email, purpose='MP2')
                    user = user[0]
                    if user.ctype == 'champ':
                        ctype = 'Champion'
                    if user.ctype == 'parti':
                        ctype = 'Participation'
                    if user.ctype == 'recog':
                        ctype = 'Recognition'
                    if user.ctype == 'ment':
                        ctype = 'Mentor'
                    event = 'IITB-AICTE Mapathon 2022'
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Team Id', user.team),
                                          ('Type', '{0} Certificate'.format(ctype)),
                                          ('Duration', '22 February to 29 March 2022')])
                elif purpose == "FOSSEE WINTER INTERNSHIP 2019":
                    intership_detail = Wintership.objects.get(email=certificate.email)
                    user_project_title = intership_detail.topic
                    duration = '{0} to {1}'.format(intership_detail.start_date, intership_detail.end_date)
                    context['intern_ship'] = True
                    event = 'FOSSEE INTERNSHIP'
                    detail = OrderedDict([('Name', name), ('Event', event), ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration)])
                elif purpose == "FOSSEE SUMMER FELLOWSHIP 2019":
                    intership_detail = Fellow2019.objects.get(email=certificate.email)
                    user_project_title = intership_detail.title
                    duration = '{0} to {1}'.format(intership_detail.start_date, intership_detail.end_date)
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('Event', purpose), ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration)])
                elif purpose == "FOSSEE SUMMER FELLOWSHIP 2020":
                    internship_detail = Fellow2020.objects.get(email=certificate.email, _type='fellow')
                    user_project_title = internship_detail.title
                    institute = internship_detail.institute
                    duration = '{0} to {1}'.format(internship_detail.start_date, internship_detail.end_date)
                    mode = internship_detail.mode
                    mode_def = internship_detail.mode_def
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', purpose),
                                          ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration),
                                          ('Mode', '{0}: {1}'.format(mode, mode_def))])
                elif purpose == "FOSSEE SUMMER FELLOWSHIP 2021":
                    internship_detail = Fellow2021.objects.filter(email=certificate.email)
                    internship_detail = internship_detail[0]
                    user_project_title = internship_detail.title
                    year = internship_detail.year
                    institute = internship_detail.institute
                    duration = '{0} to {1}'.format(internship_detail.start_date, internship_detail.end_date)
                    event = 'FOSSEE FELLOWSHIP'
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', event),
                                          ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration)])
                elif purpose == "FOSSEE FELLOWSHIP":
                    internship_detail = Fellow2021.objects.filter(email=certificate.email, purpose='F26')
                    internship_detail = internship_detail[0]
                    user_project_title = internship_detail.title
                    year = internship_detail.year
                    institute = internship_detail.institute
                    if internship_detail.exellence:
                        badge = 'Yes'
                    else:
                        badge = 'No'
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', 'purpose'),
                                          ('Completed', 'Yes'),
                                          ('Excellence Badge', badge),
                                          ('Project', user_project_title), ('Year',year)])
                elif purpose == "FOSSEE FELLOWSHIP 2022":
                    internship_detail = Fellow2021.objects.get(email=certificate.email)
                    user_project_title = internship_detail.title
                    institute = internship_detail.institute
                    duration = '{0} to {1}'.format(internship_detail.start_date, internship_detail.end_date)
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', 'FOSSEE FELLOWSHIP {0}'.format(internship_detail.year)),
                                          ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration)])
                elif purpose == "GIS":
                    internship_detail = Gisfellow.objects.get(email=certificate.email)
                    user_project_title = internship_detail.title
                    institute = internship_detail.institute
                    start_date = internship_detail.start_date
                    end_date = internship_detail.end_date
                    salutation = internship_detail.salutation
                    context['intern_ship'] = True
                    if internship_detail.kind == 'intern':
                        event = "National Geospatial Intership, 2023-2024"
                        at = 'IIT Bombay FOSSEE GIS'
                    else:
                        event = "Summer Fellowship 2023"
                        at = 'IIT Bombay FOSSEE Geospatial'
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', event),
                                          ('At', at),
                                          ('Project', user_project_title),
                                          ('start_date', start_date),
                                          ('end_date', end_date),
                                          ])
                elif purpose == "INS":
                    participant = CertificateUser.objects.get(email=certificate.email)
                    institute = participant.institute
                    event = "GIS Insights 4 - Day Advanced Workshop"
                    date = "11 - 14 December 2024"
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', event), ('Date', date),
                                          ])
                elif purpose == "CFW":
                    participant = CertificateUser.objects.get(email=certificate.email, purpose="CFW")
                    institute = participant.institute
                    event = "Online Industry Readiness Workshop on CFD"
                    date = "11 - 14 November 2025"
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', event), ('Date', date),
                                          ])
                elif purpose == "WMD":
                    participant = CertificateUser.objects.get(email=certificate.email, purpose='WMD')
                    event = "Women's Day Advanced Webinar. <br> The Power of Taking Charge"
                    date = "March 8, 2025"
                    detail = OrderedDict([('Name', name),
                                          ('Event', event),
                                          ('Organised by', 'Spoken Tutorial, IIT Bombay'),
                                          ('Date', date),
                                          ])
                elif purpose == "DAC":
                    participant = CertificateUser.objects.get(email=certificate.email, purpose='DAC')
                    event = "Desktop Applicaton Development Competition"
                    date = "From October 21, 2024 to January 3, 2025"
                    detail = OrderedDict([('Name', name),
                                           ('institute', participant.institute),  
                                          ('Event', event),
                                          ('Organised by', 'FOSSEE, IIT Bombay'),
                                          ('Date', date),
                                          ])
                elif purpose == "KOH":
                    participant = CertificateUser.objects.get(email=certificate.email, purpose="KOH")
                    event = "One Day Online Hands-on Workshop on Koha"
                    date = "23 March 2026"
                    co_hosted = "Department of Library and Information Science, Pondicherry University"
                    detail = OrderedDict([('Name', name),
                                          ('Event', event), ('Co-hosted', co_hosted), ('Date', date),
                                          ])
                elif purpose == "EFD":
                    participant = FDP.objects.get(email=certificate.email, purpose="EFD")
                    event = "Faculty Development Program on VLSI Design using eSim & Open PDKs"
                    date = "26 to 29 June 2026"
                    if participant.category == 'F':
                        role = 'Faculty'
                    else:
                        role = 'Student'
                    organised_by = "FOSSEE (Free and Open Source Software for Education) Project, IIT Bombay."
                    detail = OrderedDict([('Name', name),
                                          ('As', role),
                                          ('Event', event), ('Organised by', organised_by), ('Date', date),
                                          ])
                elif purpose == "DFD":
                    participant = FDP.objects.get(email=certificate.email, purpose="DFD")
                    event = "Online Faculty Development Program on OpenFOAM for CFD"
                    date = "02 to 05 June 2026"
                    if participant.category == 'F':
                        role = 'Faculty'
                    else:
                        role = 'Student'
                    organised_by = "FOSSEE (Free and Open Source Software for Education) Project, IIT Bombay."
                    detail = OrderedDict([('Name', name),
                                          ('As', role),
                                          ('Event', event), ('Organised by', organised_by), ('Date', date),
                                          ])
                elif purpose == "FOSSEE SUMMER INTERNSHIP 2021":
                    internships = Intern2021.objects.filter(email=certificate.email)
                    internship_detail = internships[0]
                    user_project_title = internship_detail.title
                    institute = internship_detail.institute
                    mode = internship_detail.mode
                    mode_def = internship_detail.mode_def
                    context['intern_ship'] = True
                    if internship_detail.foss == 'sti':
                        project = "Spoken Tutorial"
                    else:
                        project = "FOSSEE"
                    if 'sliwin' in internship_detail.foss:
                        event = "{0} Winter Internship {1}".format(project, internship_detail.year)
                        start_date =internship_detail.start_date
                        end_date = internship_detail.end_date
                    elif 'sliaut' in internship_detail.foss:
                        start_date =internship_detail.start_date
                        end_date = internship_detail.end_date
                        event = "{0} Autumn Internship {1}".format(project, internship_detail.year)
                    else:
                        event = "{0} Internship {1}".format(project, internship_detail.year)
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', event),
                                          ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), 
                                          ('Mode', '{0}: {1}'.format(mode, mode_def))])
                    if 'sliwin' in internship_detail.foss or 'sliaut' in internship_detail.foss:
                        detail['Start Date'] = start_date
                        detail['End Date'] = end_date
                elif purpose == "FOSSEE INTERNSHIP 2020":
                    internship_detail = Fellow2020.objects.get(email=certificate.email, _type='intern')
                    user_project_title = internship_detail.title
                    institute = internship_detail.institute
                    duration = '{0} to {1}'.format(internship_detail.start_date, internship_detail.end_date)
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('From', institute),
                                          ('Event', purpose),
                                          ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title), ('Internship Duration',duration)])
                elif purpose == "FOSSEE SUMMER FELLOWSHIP 2019 Screening Task":
                    intership_detail = EqFellow2019.objects.get(email=certificate.email)
                    user_project_title = intership_detail.floss
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('Event', purpose), ('Internship Completed', 'Yes'),
                                          ('Project', user_project_title)])
                elif purpose == 'Scilab Arduino Workshop':
                    arduino_user = Scilab_arduino.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '3 - 4 July'),
                                          ('Year', year)
                                         ])
                elif purpose in ['ACC', 'ASS', 'ACN', 'ADC']:
                    arduino_users = Arduino.objects.filter(email=certificate.email, name=name, purpose=purpose)
                    years = ''
                    for arduino_user in arduino_users:
                        years = '{0} {1}, '.format(years, arduino_user.year)
                    if purpose == 'ACN':
                        text = 'Notable Contribution'
                    else:
                        text =''
                    detail = OrderedDict([
                                      ('Name', name.title()),
                                      ('Institute', arduino_user.institute),
                                      ('Participant', 'Yes. ' + text),
                                      ('Event', 'FOSSEE Arduino Day Celebrations'),
                                      ('Year(s)', years),
                                     ])
                elif purpose in ['AHW', 'AHP', 'AHC', 'AHN']:
                    arduino_users = Arduino.objects.filter(email=certificate.email, name=name, purpose=purpose)
                    if arduino_users:
                        arduino_user = arduino_users[0]
                        if purpose == 'AHW':
                            role = 'Winner'
                        if purpose == 'AHP':
                            role = 'Participant'
                        if purpose == 'AHC':
                            role = 'Champion'
                        if purpose == 'AHN':
                            role = 'Notable Contribution'
                        detail = OrderedDict([
                                          ('Name', name.title()),
                                          ('Institute', arduino_user.institute),
                                          ('Role', role),
                                          ('Event', 'Open Source Hardware Hackathon'),
                                          ('Year(s)', arduino_user.year),
                                         ])
                elif purpose == 'ADW' or purpose == 'ADS':
                    arduino_users = ArduinoWorkshop.objects.filter(email=certificate.email, purpose=purpose)
                    arduino_user = arduino_users[0]
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', arduino_user.workshop+' Workshop'),
                                          ('Institute', arduino_user.institute),
                                          ('Date', arduino_user.date),
                                         ])
                elif purpose == 'National Level Faculty Development Program':
                    users = Nfdp.objects.filter(email=certificate.email)
                    user = users[0]
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Institute', user.institute + ', ' + user.state),
                                          ('Event', purpose),
                                          ('Details', 'Opportunities in Geospatial Technologies'),
                                          ('Day', 'May 13, 2024'),
                                          ('Participated', 'Yes'),
                                         ])
                elif purpose == 'Animate 2024':
                    users = Animate.objects.filter(email=certificate.email)
                    user = users[0]
                    if user.ctype == 'AP':
                        details = 'Submitted a good animation'
                    elif user.ctype == 'P':
                        details = '{0} Prize'.format(user.position)
                    elif user.ctype == 'SP':
                        details = 'Special Prize under the theme {0}'.format(user.theme)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Animation name', user.title),
                                          ('Event', purpose),
                                          ('Details', details),
                                          ('Duration', 'March 2024 to June 2024'),
                                         ])
                elif purpose == 'Animate 2025':
                    users = Animate.objects.filter(email=certificate.email, year=2025)
                    user = users[0]
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Animation category', user.theme),
                                          ('Event', purpose),
                                          ('Details', user.position),
                                          ('Duration', 'June 2025 to August 2025'),
                                         ])
                elif purpose == 'Faculty Development Program':
                    users = Ffdp.objects.filter(email=certificate.email)
                    user = users[0]
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Institute', user.institute + ', ' + user.state),
                                          ('Event', purpose),
                                          ('Details', 'Faculty Development Program on Free/ Libre Open Source Software for Education'),
                                          ('Day', 'July 13, 2024'),
                                          ('Participated', 'Yes'),
                                         ])
                elif purpose == 'VIT Faculty Appreciation':
                    users = Vit.objects.filter(email=certificate.email)
                    user = users[0]
                    year = user.year
                    if year == '2025':
                        foss = user.foss
                        dates = user.dates
                    else:
                        foss = 'Domain support and guidance in the creation of spoken tutorials on NS-3.'
                        dates = 'From July 2023 to March 2024'
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Details', foss),
                                          ('Days', dates),
                                         ])
                elif purpose == 'eSim Faculty Meet':
                    faculty = Esim_faculty.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '22 August'),
                                          ('Year', year)
                                        ])
                elif purpose == 'Osdag Workshop':
                    osdag_workshop = Osdag_WS.objects.get(email=certificate.email)
                    days = '%s to %s' % (datetime.strftime(osdag_workshop.start_date, '%d %b'),
                                         datetime.strftime(osdag_workshop.end_date, '%d %b'))
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', days),
                                          ('Year', year)
                                          ])
                elif purpose == 'Drupal Workshop':
                    drupal_ws = Drupal_WS.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                         ('Name', name),
                                         ('Event', purpose),
                                         ('Date', drupal_ws.date),
                                         ])
                elif purpose == 'OpenModelica Workshop':
                    faculty = OpenModelica_WS.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '4-5 January'),
                                          ('Year', year)
                                          ])
                elif purpose == 'Python Workshop':
                    faculty = Python_Workshop.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', faculty.ws_date),
                                          ('Year', year)
                                          ])
                elif purpose == 'NCCPS 2018 Conference':
                    faculty = NCCPS_2018.objects.get(email=certificate.email)
                    detail = OrderedDict([
					  ('Name', name), ('Event', purpose),
                                          ('Days', '26 November'),
                                          ('Year', year)
                                          ])
                elif purpose == 'SciPy India 2018':
                    faculty = Scipy_2018.objects.get(email=certificate.email)
                    detail = OrderedDict([
					  ('Name', name), ('Event', purpose),
                                          ('Days', '21 - 22 December'),
                                          ('Year', year)
                                          ])
                elif purpose == 'Python 2day Workshop':
                    faculty = Python_Workshop_adv.objects.get(email=certificate.email, purpose='P2W')
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', faculty.ws_date),
                                          ('Year', year)
                                          ])
                elif purpose == 'Python 3day Workshop':
                    faculty = Python_Workshop_BPPy.objects.filter(email=certificate.email, purpose='P3W')
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', [f.ws_date for f in faculty]),
                                          ('Year', year)
                                          ])
                elif purpose == 'Self Learning':
                    self_workshop = Python_Workshop_BPPy.objects.filter(email=certificate.email, purpose='sel')
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', [str(ws.ws_date) for ws in self_workshop]),
                                          ('Year', year)
                                          ])
                elif purpose == "Python Coordinators' Workshop 2019":
                    self_workshop = Python_Workshop_BPPy.objects.filter(email=certificate.email, purpose='PYC')
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', [str(ws.ws_date) for ws in self_workshop]),
                                          ('Year', year)
                                          ])
                elif purpose == 'Scilab Workshop 2019':
                    self_workshop = Scilab_Workshop_2019.objects.get(email=certificate.email, purpose='SCI')
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', self_workshop.ws_date),
                                          ('Year', year)
                                          ])
                elif purpose == 'Scilab Workshop 2019, IIT Bombay(Support)':
                    self_workshop = ScilabSupport.objects.filter(email=certificate.email, purpose='SSS')
                    if self_workshop:
                        purpose = "{0} for the Scilab Workshop 2019, IIT Bombay".format([str(ws.role) for ws in self_workshop])
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '04 May'),
                                          ('Year', year)
                                          ])
                elif purpose == 'Python Workshop 2019, IIT Bombay(Support)':
                    self_workshop = PythonSupport.objects.filter(email=certificate.email, purpose='PSS')
                    if self_workshop:
                        purpose = "{0} for the Python Workshop 2019, IIT Bombay".format([str(ws.role) for ws in self_workshop])
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '22 June'),
                                          ('Year', year)
                                          ])
                elif purpose == 'Linux Workshop 2019, IIT Bombay(Support)':
                    self_workshop = LinuxSupport.objects.filter(email=certificate.email, purpose='LSS')
                    if self_workshop:
                        purpose = "{0} for the Linux Workshop 2019, IIT Bombay".format([str(ws.role) for ws in self_workshop])
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '23 August'),
                                          ('Year', year)
                                          ])
                elif purpose == "C-C++ Workshop 2020, IIT Bombay(Support)":
                    self_workshop = CPPSupport.objects.filter(email=certificate.email, purpose='CPS')
                    if self_workshop:
                        purpose = "{0} for the C-C++ Workshop 2020, IIT Bombay".format(', '.join([str(ws.role) for ws in self_workshop]))
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '29 February'),
                                          ('Year', year)
                                          ])
                elif purpose == "FOSS Workshop, IIT Bombay(Support)":
                    self_workshop = SupportAll.objects.filter(email=certificate.email, purpose='FSA')
                    if self_workshop:
                        roles = ', '.join([str(ws.role) for ws in self_workshop])
                        foss = ', '.join([str(ws.foss) for ws in self_workshop])
                        date = ', '.join([str(ws.year) for ws in self_workshop])
                        date = '08 February 2020'
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Roles', roles),
                                          ('FOSS', foss),
                                          ('Date', date)
                                          ])
                elif purpose == 'eSim Workshop 2019, IIT Bombay(Support)':
                    self_workshop = EsimSupport.objects.filter(email=certificate.email, purpose='ESS')
                    if self_workshop:
                        purpose = "{0} for the eSim Workshop 2019, IIT Bombay".format([str(ws.role) for ws in self_workshop])
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '21 September'),
                                          ('Year', year)
                                          ])
                elif purpose == 'R Workshop 2019, IIT Bombay(Support)':
                    date = None
                    self_workshop = RSupport.objects.filter(email=certificate.email, purpose='RSS')
                    if self_workshop:
                        purpose = "{0} for the eSim Workshop 2019, IIT Bombay".format([str(ws.role) for ws in self_workshop])
                        date = [str(ws.date) for ws in self_workshop]
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', date),
                                          ('Year', year)
                                          ])
                elif purpose == "FOSSEE Workshop Test Certificate":
                    tests = FOSSWorkshopTest.objects.filter(email=certificate.email, purpose='FWT')
                    foss = None
                    grades = None
                    if tests:
                        foss = [str(f) for f in tests.values_list('foss', flat=True)]
                        grades = [str(g) for g in tests.values_list('grade', flat=True)]
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('FOSS', foss),
                                          ('Grades respectively', grades),
                                          ])
                elif purpose == "FOSSEE Animation Workshop Certificate":
                    users = AnimationParticipant.objects.filter(email=certificate.email)
                    workshops = None
                    days = 0
                    date = None
                    if users:
                        user = users[0]
                        workshops = user.animationworkshop_set.all()
                    if workshops:
                        ws = workshops[0]
                        purpose = "{0}".format(ws.name)
                        days = ws.no_of_days
                        date = ws.date
                    else:
                        name = "Not Verified"
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', days),
                                          ('Date', date)
                                          ])
                elif purpose == "FOSSEE Animation Internship Certificate":
                    users = AnimationInternship.objects.filter(email=certificate.email)
                    if users:
                        user = users[0]
                    detail = OrderedDict([
                                          ('Name', user.student),
                                          ('Institute/University', user.institute),
                                          ('Internship', user.name),
                                          ('Duration', user.duration)
                                          ])
                elif purpose == "FOSSEE Animation Contribution Certificate":
                    users = AnimationContribution.objects.filter(email=certificate.email)
                    if users:
                        user = users[0]
                        topics = users.values_list('name', flat=True)
                        dates = users.values_list('date', flat=True)
                    detail = OrderedDict([
                                          ('Name', user.student),
                                          ('Institute/University', user.institute),
                                          ('Contribution(s)', ', '.join(topics)),
                                          ('Date(s)', ', '.join(dates)),
                                          ])
                elif purpose == 'Python Workshop 2019, IIT Bombay':
                    self_workshop = Pymain.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('college', self_workshop.college),
                                          ('organiser', self_workshop.organiser),
                                          ('Event', purpose),
                                          ('Days', self_workshop.date),
                                          ])
                elif purpose == "Linux Coordinators'  Workshop 2019, IIT Bombay":
                    self_workshop = Linuxcoord.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('college', self_workshop.college),
                                          ('Event', purpose),
                                          ('Days', self_workshop.date),
                                          ])
                elif purpose == "Esim Coordinators' Workshop 2019, IIT Bombay":
                    self_workshop = Esimcoord.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('college', self_workshop.college),
                                          ('Event', purpose),
                                          ('Days', self_workshop.date),
                                          ])
                elif purpose == 'eSim Workshop':
                    faculty = eSim_WS.objects.get(email=certificate.email)
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '11 June'),
                                          ('Year', year)
                                          ])
                elif purpose == 'SciPy India':
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '14 - 16 December'),
                                          ('Year', year)
                                          ])
                elif purpose == 'SciPy India 2016':
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '10 - 11 December'),
                                          ('Year', year)
                                          ])
                elif purpose == 'OpenFOAM Symposium':
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Event', purpose),
                                          ('Days', '27 February'),
                                          ('Year', year)
                                          ])
                elif purpose == 'DrupalCamp Mumbai':
                    drupal_user = Drupal_camp.objects.get(email=certificate.email)
                    DAY = drupal_user.attendance
                    if DAY == 1:
                        day = 'Day 1'
                    elif DAY == 2:
                        day = 'Day 2'
                    elif DAY == 3:
                        day = 'Day 1 and Day 2'
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Attended', day),
                                          ('Event', purpose),
                                          ('Year', year)
                                          ])
                elif purpose == 'FreeEDA Textbook Companion':
                    user_books = Tbc_freeeda.objects.filter(email=certificate.email).values_list('book')
                    books = [book[0] for book in user_books]
                    detail = OrderedDict([
                                          ('Name', name),
                                          ('Participant', 'Yes'),
                                          ('Project', 'FreeEDA Textbook Companion'),
                                          ('Books completed', ','.join(books))])
                else:
                    detail = '{0} had attended {1} {2}'.format(name, purpose, year)
            elif type == 'A' or type == 'T':
                detail = '{0} had presented paper on {3} in the {1} {2}'.format(name, purpose, year, paper)
                if purpose == 'SciPy India':
                    detail = OrderedDict([('Name', name), ('Event', purpose), ('paper', paper), ('Days', '14 - 16 December'), ('Year', year)])
                elif purpose == 'SciPy India 2016':
                    detail = OrderedDict([('Name', name), ('Event', purpose), ('paper', paper), ('Days', '10 - 11 December'), ('Year', year)])
                elif purpose == 'OpenFOAM Symposium':
                    detail = OrderedDict([('Name', name), ('Event', purpose), ('paper', paper), ('Days', '27 February'), ('Year', year)])
                elif purpose == 'FOSSEE Internship':
                    intership_detail = Internship_participant.objects.get(email=certificate.email)
                    user_project_title = Internship_participant.objects.filter(email=certificate.email)
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('Internship Completed', 'Yes'),
                                          ('Project', intership_detail.project_title), ('Internship Duration', intership_detail.internship_project_duration), ('Superviser Name', intership_detail.superviser_name_detail)])
                elif purpose == 'FOSSEE Internship 2016':
                    intership_detail = Internship16_participant.objects.get(email=certificate.email)
                    user_project_title = Internship16_participant.objects.filter(email=certificate.email)
                    context['intern_ship'] = True
                    detail = OrderedDict([('Name', name), ('Internship Completed', 'Yes'),
                                          ('Project', intership_detail.project_title), ('Internship Duration', intership_detail.internship_project_duration)])
                else:
                    detail = '{0} had attended {1} {2}'.format(name, purpose, year)
            elif type == 'W':
                detail = '{0} had attended workshop on {3} in the {1} {2}'.format(name, purpose, year, workshop)
            context['serial_key'] = True
        except Certificate.DoesNotExist:
            detail = 'User does not exist'
            context["invalidserial"] = 1
        context['detail'] = detail
        return context
    if _type == 'number':
        try:
            certificate = Certificate.objects.get(serial_no=serial)
            name = certificate.name
            paper = certificate.paper
            workshop = certificate.workshop
            certificate.verified += 1
            certificate.save()
            purpose, year, type = _get_detail(serial)
            if type == 'P':
                if purpose == 'DrupalCamp Mumbai':
                    drupal_user = Drupal_camp.objects.get(email=certificate.email)
                    DAY = drupal_user.attendance
                    if DAY == 1:
                        day = 'Day 1'
                    elif DAY == 2:
                        day = 'Day 2'
                    elif DAY == 3:
                        day = 'Day 1 and Day 2'
                    detail = {}
                    detail['Name'] = name
                    detail['Attended'] = day
                    detail['Event'] = purpose
                    detail['Year'] = year
                else:
                    detail = '{0} had attended {1} {2}'.format(name, purpose, year)
            elif type == 'A' or type == 'T':
                detail = '{0} had presented paper on {3} in the {1} {2}'.format(name, purpose, year, paper)
            elif type == 'W':
                detail = '{0} had attended workshop on {3} in the {1} {2}'.format(name, purpose, year, workshop)
            context['detail'] = detail
        except Certificate.DoesNotExist:
            context["invalidserial"] = 1
        return context


def verify(request, serial_key=None):
    context = {}
    ci = RequestContext(request)
    detail = None
    if serial_key is not None:
        context = verification(serial_key, 'key')
        return render_to_response('verify.html', context, ci)
    if request.method == 'POST':
        serial_no = request.POST.get('serial_no').strip()
        context = verification(serial_no, 'number')
        if 'invalidserial' in context:
            context = verification(serial_no, 'key')
        return render_to_response('verify.html', context, ci)
    return render_to_response('verify.html', {}, ci)


def _get_detail(serial_no):
    purpose = None
    if serial_no[0:3] == 'SLC':
        purpose = 'Scilab Conference'
    elif serial_no[0:3] == 'SPC':
        purpose = 'SciPy India'
    elif serial_no[0:3] == 'S16':
        purpose = 'SciPy India 2016'
    elif serial_no[0:3] == 'DCM':
        purpose = 'DrupalCamp Mumbai'
    elif serial_no[0:3] == 'FET':
        purpose = 'FreeEDA Textbook Companion'
    elif serial_no[0:3] == 'DWS':
        purpose = 'DWSIM Workshop'
    elif serial_no[0:3] == 'SCA':
        purpose = 'Scilab Arduino Workshop'
    elif serial_no[0:3] == 'ESM':
        purpose = 'eSim Faculty Meet'
    elif serial_no[0:3] == 'OWS':
        purpose = 'Osdag Workshop'
    elif serial_no[0:3] == 'DRP':
        purpose = 'Drupal Workshop'
    elif serial_no[0:3] == 'OMW':
        purpose = 'OpenModelica Workshop'
    elif serial_no[0:3] == 'PWS':
        purpose = 'Python Workshop'
    elif serial_no[0:3] == 'P2W':
        purpose = 'Python 2day Workshop'
    elif serial_no[0:3] == 'P3W':
        purpose = 'Python 3day Workshop'
    elif serial_no[0:3] == 'EWS':
        purpose = 'eSim Workshop'
    elif serial_no[0:3] == 'OFC':
        purpose = 'OpenFOAM Symposium'
    elif serial_no[0:3] == 'FIC':
        purpose = 'FOSSEE Internship'
    elif serial_no[0:3] == 'F16':
        purpose = 'FOSSEE Internship 2016'
    elif serial_no[0:3] == 'S17':
        purpose = 'SciPy India 2017'
    elif serial_no[0:3] == 'S18':
        purpose = 'SciPy India 2018'
    elif serial_no[0:3] == 'S19':
        purpose = 'SciPy India 2019'
    elif serial_no[0:3] == 'S20':
        purpose = 'SciPy India'
    elif serial_no[0:3] == 'CFC':
        purpose = 'Complex Fluids Symposium'
    elif serial_no[0:3] == 'sel':
        purpose = 'Self Learning'
    elif serial_no[0:3] == 'SCI':
        purpose = 'Scilab Workshop 2019'
    elif serial_no[0:3] == 'NC8':
        purpose = 'NCCPS 2018 Conference'
    elif serial_no[0:3] == 'PYC':
        purpose = "Python Coordinators' Workshop 2019"
    elif serial_no[0:3] == 'FEL':
        purpose = "FOSSEE SUMMER FELLOWSHIP 2019"
    elif serial_no[0:3] == 'FL2':
        purpose = "FOSSEE SUMMER FELLOWSHIP 2020"
    elif serial_no[0:3] == 'F21':
        purpose = "FOSSEE SUMMER FELLOWSHIP 2021"
    elif serial_no[0:3] == 'F26':
        purpose = "FOSSEE FELLOWSHIP"
    elif serial_no[0:3] == 'IT2':
        purpose = "FOSSEE SUMMER INTERNSHIP 2021"
    elif serial_no[0:3] == 'IN2':
        purpose = "FOSSEE INTERNSHIP 2020"
    elif serial_no[0:3] == 'FEQ':
        purpose = "FOSSEE SUMMER FELLOWSHIP 2019 Screening Task"
    elif serial_no[0:3] == 'OSD':
        purpose = 'Osdag Workshop 2019, IIT Bombay'
    elif serial_no[0:3] == 'PYM':
        purpose = 'Python Workshop 2019, IIT Bombay'
    elif serial_no[0:3] == 'LXC':
        purpose = "Linux Coordinators'  Workshop 2019, IIT Bombay"
    elif serial_no[0:3] == 'ESC':
        purpose = "Esim Coordinators' Workshop 2019, IIT Bombay"
    elif serial_no[0:3] == 'SSS':
        purpose = "Scilab Workshop 2019, IIT Bombay(Support)"
    elif serial_no[0:3] == 'PSS':
        purpose = "Python Workshop 2019, IIT Bombay(Support)"
    elif serial_no[0:3] == 'LSS':
        purpose = "Linux Workshop 2019, IIT Bombay(Support)"
    elif serial_no[0:3] == 'ESS':
        purpose = "eSim Workshop 2019, IIT Bombay(Support)"
    elif serial_no[0:3] == 'CPS':
        purpose = "C-C++ Workshop 2020, IIT Bombay(Support)"
    elif serial_no[0:3] == 'FSA':
        purpose = "FOSS Workshop, IIT Bombay(Support)"
    elif serial_no[0:3] == 'RSS':
        purpose = "R Workshop 2019, IIT Bombay(Support)"
    elif serial_no[0:3] == 'FAC':
        purpose = "FOSSEE Animation Workshop Certificate"
    elif serial_no[0:3] == 'FAI':
        purpose = "FOSSEE Animation Internship Certificate"
    elif serial_no[0:3] == 'FAO':
        purpose = "FOSSEE Animation Contribution Certificate"
    elif serial_no[0:3] == 'FWT':
        purpose = "FOSSEE Workshop Test Certificate"
    elif serial_no[0:3] == 'WIC':
        purpose = "FOSSEE WINTER INTERNSHIP 2019"
    elif serial_no[0:3] == 'FD0':
        purpose = 'FDP 2020, FOSSEE'
    elif serial_no[0:3] == 'OFM':
        purpose = 'OpenFOAM 2020, FOSSEE'
    elif serial_no[0:3] == 'PCC':
        purpose = 'Python Course Certificate'
    elif serial_no[0:3] == 'SCH':
        purpose = 'Scilab Toolbox Hackathon 2020'
    elif serial_no[0:3] == 'RAP':
        purpose = 'R Workshop 2020'
    elif serial_no[0:3] == 'SYH':
        purpose = 'Synfig Animation Hackathon 2020'
    elif serial_no[0:3] == 'SCS':
        purpose = 'scsh'
    elif serial_no[0:3] == 'OFH':
        purpose = 'OpenFOAM Hackathon 2023'
    elif serial_no[0:3] == 'PYH':
        purpose = 'Python Hackathon 2022'
    elif serial_no[0:3] == 'MAP':
        purpose = 'Mapathon 2020'
    elif serial_no[0:3] == 'MP2':
        purpose = 'Mapathon 2022'
    elif serial_no[0:3] == 'EMC':
        purpose = 'eSim Marathon 2021'
    elif serial_no[0:3] == 'EM2':
        purpose = 'eSim Marathon 2022'
    elif serial_no[0:3] == 'EM5':
        purpose = 'eSim Marathon 2025'
    elif serial_no[0:3] == 'MSM':
        purpose = 'Mixed Signal Marathon 2022'
    elif serial_no[0:3] == 'OSW':
        purpose = 'OSW'
    elif serial_no[0:3] == 'MP3':
        purpose = 'IIT Bombay Mapathon 2023'
    elif serial_no[0:3] == 'MP4':
        purpose = 'MP4'
    elif serial_no[0:3] == 'MP5':
        purpose = 'MP5'
    elif serial_no[0:3] == 'HK5':
        purpose = 'HK5'
    elif serial_no[0:3] == 'AIA':
        purpose = 'All India 2D Animation Hackathon 2023'
    elif serial_no[0:3] == 'ADC':
        purpose = 'ADC'
    elif serial_no[0:3] == 'ADW':
        purpose = 'ADW'
    elif serial_no[0:3] == 'ADS':
        purpose = 'ADS'
    elif serial_no[0:3] == 'ASS':
        purpose = 'ASS'
    elif serial_no[0:3] == 'ACC':
        purpose = 'ACC'
    elif serial_no[0:3] == 'ACN':
        purpose = 'ACN'
    elif serial_no[0:3] == 'AHP':
        purpose = 'AHP'
    elif serial_no[0:3] == 'AHW':
        purpose = 'AHW'
    elif serial_no[0:3] == 'AHC':
        purpose = 'AHC'
    elif serial_no[0:3] == 'AHN':
        purpose = 'AHN'
    elif serial_no[0:3] == 'VIT':
        purpose = 'VIT Faculty Appreciation'
    elif serial_no[0:3] == 'NFP':
        purpose = 'National Level Faculty Development Program'
    elif serial_no[0:3] == 'FFP':
        purpose = 'Faculty Development Program'
    elif serial_no[0:3] == 'GIS':
        purpose = 'GIS'
    elif serial_no[0:3] == 'ANI':
        purpose = 'Animate 2024'
    elif serial_no[0:3] == 'AN5':
        purpose = 'Animate 2025'
    elif serial_no[0:3] == 'IOT':
        purpose = 'IOT'
    elif serial_no[0:3] == 'INS':
        purpose = 'INS'
    elif serial_no[0:3] == 'CFW':
        purpose = 'CFW'
    elif serial_no[0:3] == 'WMD':
        purpose = 'WMD'
    elif serial_no[0:3] == 'DAC':
        purpose = 'DAC'
    elif serial_no[0:3] == 'KOH':
        purpose = 'KOH'
    elif serial_no[0:3] == 'EFD':
        purpose = 'EFD'
    elif serial_no[0:3] == 'DFD':
        purpose = 'DFD'

    year = '20%s' % serial_no[3:5]
    return purpose, year, serial_no[-1]


def create_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_SLC2014Pcertificate'
            download_file_name = 'SLC2014Pcertificate.pdf'
        elif type == 'A':
            template = 'template_SLC2014Acertificate'
            download_file_name = 'SLC2014Acertificate.pdf'
        elif type == 'W':
            template = 'template_SLC2014Wcertificate'
            download_file_name = 'SLC2014Wcertificate.pdf'

        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name.title(), qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name.title(), qr_code=qrcode,
                                                  paper=paper)
        elif type == 'W':
            content_tex = content.safe_substitute(name=name.title(), qr_code=qrcode,
                                                  workshop=workshop)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def _clean_certificate_certificate(path, file_name):
    clean_process = subprocess.Popen('make -C {0} clean file_name={1}'.format(path, file_name),
                                     shell=True)
    clean_process.wait()


def _make_certificate_certificate(path, type, file_name):
    command = 'participant_cert'
    if type == 'P':
        command = 'participant_cert'
    elif type == 'A':
        command = 'paper_cert'
    elif type == 'W':
        command = 'workshop_cert'
    elif type == 'T':
        command = 'workshop_cert'
    process = subprocess.Popen('timeout 15 make -C {0} {1} file_name={2}'.format(path, command, file_name),
                               stderr=subprocess.PIPE, shell=True)
    err = process.communicate()[1]
    return process.returncode, err


def feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='SLC')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='SLC')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = 'Thank you for the feedback. You can download your certificate.'
                return render_to_response('download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('feedback.html', context, ci)


def scipy_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='SPC')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='SPC')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('scipy_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'SPC'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = 'Thank you for the feedback. You can download your certificate.'
                return render_to_response('scipy_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('scipy_feedback.html', context, ci)


def scipy_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Scipy_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download.html', context, context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = Scipy_speaker.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scipy_speaker.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_download.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        name = user.name
        purpose = user.purpose
        year = '14'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        qrcode = 'NAME: {0}; SERIAL-NO: {1}; '.format(name, serial_no)
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            certificate = create_scipy_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            certificate = create_scipy_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no, counter=1, workshop=workshop, paper=paper)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download.html', context, ci)
    context['message'] = 'You can download the certificate'
    return render_to_response('scipy_download.html', context, ci)


def create_scipy_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_SPC2014Pcertificate'
            download_file_name = 'SPC2014Pcertificate.pdf'
        elif type == 'A':
            template = 'template_SPC2014Acertificate'
            download_file_name = 'SPC2014Acertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name.title(), qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name.title(), qr_code=qrcode,
                                                  paper=paper)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def drupal_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='DMC')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='DMC')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('drupal_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'DMC'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('drupal_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('drupal_feedback.html', context, ci)


def drupal_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/drupal_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Drupal_camp.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('drupal_download.html',
                                          context, context_instance=ci)
            else:
                user = user[0]
        fname = user.firstname
        lname = user.lastname
        name = '{0} {1}'.format(fname, lname)
        purpose = user.purpose
        DAY = user.attendance
        if DAY == 1:
            day = 'Day 1'
        elif DAY == 2:
            day = 'Day 2'
        elif DAY == 3:
            day = 'Day 1 and Day 2'
        else:
            context['notregistered'] = 2
            return render_to_response('drupal_download.html', context,
                                      context_instance=ci)
        year = '15'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'https://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'day': day, 'serial_key': old_user.short_key}
            certificate = create_drupal_certificate(certificate_path, details,
                                                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'https://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name, 'day': day, 'serial_key': short_key}
            certificate = create_drupal_certificate(certificate_path, details,
                                                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no,
                                            counter=1, workshop=workshop,
                                            paper=paper,
                                            serial_key=serial_key,
                                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('drupal_download.html', context, ci)
    context['message'] = ''
    return render_to_response('drupal_download.html', context, ci)


def create_drupal_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_DCM2015Pcertificate'
        download_file_name = 'DCM2015Pcertificate.pdf'

        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                                              day=name['day'],
                                              serial_key=name['serial_key'],
                                              qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def tbc_freeeda_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/tbc_freeeda_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Tbc_freeeda.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('tbc_freeeda_download.html',
                                          context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        college = user.college
        book = user.book
        author = user.author
        purpose = user.purpose
        year = '15'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'book': book, 'college': college, 'author': author, 'serial_key': old_user.short_key}
            certificate = create_freeeda_certificate(certificate_path, details,
                                                     qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name, 'book': book, 'college': college, 'author': author, 'serial_key': short_key}
            certificate = create_freeeda_certificate(certificate_path, details,
                                                     qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no, counter=1, workshop=workshop,
                                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('tbc_freeeda_download.html', context, ci)
    context['message'] = ''
    return render_to_response('tbc_freeeda_download.html', context, ci)


def create_freeeda_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_FET2015Pcertificate'
        download_file_name = 'FET2015Pcertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                                              book=name['book'], author=name['author'], college=name['college'],
                                              serial_key=name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def dwsim_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='DWS')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='DWS')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('dwsim_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'DWS'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('dwsim_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('dwsim_feedback.html', context, ci)


def dwsim_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/dwsim_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Dwsim_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('dwsim_download.html',
                                          context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        year = '15'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_dwsim_certificate(certificate_path, details,
                                                   qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_dwsim_certificate(certificate_path, details,
                                                   qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no, counter=1, workshop=workshop,
                                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('dwsim_download.html', context, ci)
    context['message'] = ''
    return render_to_response('dwsim_download.html', context, ci)


def create_dwsim_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_DWS2015Pcertificate'
        download_file_name = 'DWS2015Pcertificate.pdf'

        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                                              serial_key=name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def arduino_google_feedback(request):
    return render_to_response('arduino_google_feedback.html')


def arduino_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='SCA')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='SCA')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('arduino_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'SCA'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('arduino_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('arduino_feedback.html', context, ci)


def arduino_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scilab_arduino_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Scilab_arduino.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('arduino_download.html',
                                          context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        year = '15'
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_arduino_certificate(certificate_path, details,
                                                     qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_arduino_certificate(certificate_path, details,
                                                     qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no, counter=1, workshop=workshop,
                                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('arduino_download.html', context, ci)
    context['message'] = ''
    return render_to_response('arduino_download.html', context, ci)


def create_arduino_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_SCA2015Pcertificate'
        download_file_name = 'SCA2015Pcertificate.pdf'

        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                                              serial_key=name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def osdag_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/osdag_workshop_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        ws_date = request.POST.get('ws_date')
        ws_date = datetime.strptime(ws_date, '%Y-%m-%d')
        paper = None
        workshop = None
        if type == 'P':
            users = Osdag_WS.objects.filter(email=email, start_date=ws_date)
            if not users:
                context["notregistered"] = 1
                return render_to_response('osdag_workshop_download.html',
                                          context, context_instance=ci)
            else:
                user = users[0]
        name = user.name
        purpose = user.purpose
        year = user.start_date.year
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, str(year)[2:], hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        details = {
            'name': name, 'year': year,
            'college': user.college,
            'start_date': datetime.strftime(user.start_date, '%d %B'),
            'end_date': datetime.strftime(user.end_date, '%d %b')
        }
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details.update({'serial_key': old_user.short_key})
            certificate = create_osdag_workshop_certificate(certificate_path, details,
                                                            qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    details.update({'serial_key': short_key})
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            certificate = create_osdag_workshop_certificate(certificate_path, details,
                                                            qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no, counter=1, workshop=workshop,
                                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('osdag_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('osdag_workshop_download.html', context, ci)


def osdag_workshop_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='OWS')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='OWS')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('osdag_workshop_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'OWS'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('osdag_workshop_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('osdag_workshop_feedback.html', context, ci)


def create_osdag_workshop_certificate(certificate_path, details, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        template = 'template_OWS2016Pcertificate'
        download_file_name = 'OWS%sPcertificate.pdf' % (details['year'])
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key = details['serial_key'], qr_code=qrcode, college=details['college'],
                date='%s %s' % (details['start_date'], details['year']))
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name), 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def drupal_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/drupal_workshop_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Drupal_WS.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('drupal_workshop_download.html',
                                          context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        status = 'successfully completed' if user.status else 'participated in'
        ws_date = user.date
        ws_date = datetime.strftime(ws_date, '%d %B %Y')
        year = ws_date[-2:]
        id = int(user.id)
        hexa = hex(id).replace('0x', '').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'https://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {
            'name': name, 'serial_key': old_user.short_key,
            'status': status, 'ws_date': ws_date
            }
            certificate = create_drupal_workshop_certificate(certificate_path, details,
                                                             qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'https://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {
            'name': name,  'serial_key': short_key,
            'status': status, 'ws_date': ws_date
            }
            certificate = create_drupal_workshop_certificate(certificate_path, details,
                                                             qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                                            serial_no=serial_no, counter=1, workshop=workshop,
                                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('drupal_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('drupal_workshop_download.html', context, ci)


def create_drupal_workshop_certificate(certificate_path, detail, qrcode, type, paper, workshop, file_name):
    error = False
    err = None
    try:
        year = detail["ws_date"][-4:]
        download_file_name = None
        template = 'template_DWS2018Pcertificate'
        download_file_name = 'DWS%sPcertificate.pdf'% year

        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=detail['name'].title(),
                                              serial_key=detail['serial_key'], qr_code=qrcode,
                                              status=detail['status'], ws_date=detail['ws_date']
                                              )
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

def esim_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/esim_workshop_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = eSim_WS.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('esim_workshop_download.html',
                        context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        year = '16'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esim_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esim_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('esim_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esim_workshop_download.html', context, ci)



def esim_workshop_feedback(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='EWS')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='EWS')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('esim_workshop_download.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'EWS'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('esim_workshop_download.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('esim_workshop_feedback.html', context, ci)



def create_esim_workshop_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_EWS2016Pcertificate'
        download_file_name = 'EWS2016Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key = name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def esim_google_feedback(request):
    return render_to_response('esim_google_feedback.html')



def esim_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/esim_faculty_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = Esim_faculty.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('esim_download.html',
                        context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        year = '15'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esim_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esim_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('esim_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esim_download.html', context, ci)


def create_esim_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        template = 'template_ESM2015Pcertificate'
        download_file_name = 'ESM2015Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key = name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

###############################################################################
# SciPy 2015
###############################################################################

def scipy_feedback_2015(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='SPC2015')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='SPC2015')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('scipy_download_2015.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'SPC2015'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('scipy_download_2015.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('scipy_feedback_2015.html', context, ci)


def scipy_download_2015(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2015/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Scipy_participant_2015.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2015.html', context, context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = Scipy_speaker_2015.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scipy_speaker_2015.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2015.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_download_2015.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        name = user.name
        purpose = user.purpose
        year = '15'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_scipy_certificate_2015(certificate_path, details, qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_scipy_certificate_2015(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download_2015.html', context, ci)
    context['message'] = ''
    return render_to_response('scipy_download_2015.html', context, ci)


def create_scipy_certificate_2015(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_SPC2015Pcertificate'
            download_file_name = 'SPC2015Pcertificate.pdf'
        elif type == 'A':
            template = 'template_SPC2015Acertificate'
            download_file_name = 'SPC2015Acertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


@csrf_exempt
def scipy_feedback_2016(request):
   return render_to_response('scipy_feedback_2016.html')


@csrf_exempt
def scipy_download_2016(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2016/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Scipy_participant_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
            paper = "paper name temporary"
        elif type == 'A':
            if paper:
                user = Scipy_speaker_2016.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scipy_speaker_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        elif type == 'W':
            if paper:
                user = Scipy_workshop_2016.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scipy_workshop_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        elif type == 'T':
            if paper:
                user = Scipy_TA_2016.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = Scipy_TA_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        name = user.name
        email = user.email
        purpose = user.purpose
        year = '16'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')


        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_certificate_2016(certificate_path, details, qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                context['error'] = False
                return render_to_response( 'scipy_download_2016.html', context)
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_certificate_2016(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return render(request, 'scipy_download_2016.html')

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download_2016.html', context, ci)
    context['message'] = ''
    return render_to_response('scipy_download_2016.html', context, ci)


@csrf_exempt
def create_scipy_certificate_2016(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_SPC2016Pcertificate'
            download_file_name = 'SPC2016Pcertificate.pdf'
        elif type == 'W':
            template = 'template_SPC2016Wcertificate'
            download_file_name = 'SPC2016Wcertificate.pdf'
        elif type == 'A':
            template = 'template_SPC2016Acertificate'
            download_file_name = 'SPC2016Acertificate.pdf'
        elif type == 'T':
            template = 'template_SPC2016Tcertificate'
            download_file_name = 'SPC2016Tcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        elif type == 'W':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        elif type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            path = os.path.join(certificate_path, str(file_name)+ ".pdf")
            try :
                sender_name = "scipy"
                sender_email = "scipy@fossee.in"
                subject = "SciPy India 2016 - Certificate"
                to = ['scipy@fossee.in', name['email'],]

                message_text = """Dear Participant,\n\nPlease find attached the participation certificate for SciPy India 2016.\nIf you wish to print this certificate, for optimal printing, please follow these instructions:\n\nRecommended Paper: Ivory (Matt or Glossy) White \nRecommended GSM: Minimum of 170\nSize:  Letter size (8.5 x 11 in)\nPrint Settings: Fit to page\n\nRegards,\nSciPy India Team."""
                message_html = """Dear Participant,<br><br>Please find attached the participation certificate for SciPy India 2016.<br>If you wish to print this certificate, for optimal printing, please follow these instructions:<br><br>Recommended Paper: Ivory (Matt or Glossy) White <br>Recommended GSM: Minimum of 170<br>Size:  Letter size (8.5 x 11 in)<br>Print Settings: Fit to page<br><br>Regards,<br>SciPy India Team."""
                email = EmailMultiAlternatives(
                    subject,message_text,
                    sender_email, to,
                    headers={"Content-type":"text/html;charset=iso-8859-1"}
                )
                email.attach_alternative(message_html, "text/html")
                email.attach_file(path)
                email.send(fail_silently=True)

            except Exception as e:
                pass
            _clean_certificate_certificate(certificate_path, file_name)
            return [None, False]
        else:
            error = True

    except Exception, e:
        error = True
    return [None, error]




@csrf_exempt
def openmodelica_feedback_2017(request):
   return render_to_response('openmodelica_feedback_2017.html')


@csrf_exempt
def openmodelica_download_2017(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/openmodelica_workshop_template/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        paper = None
        workshop = None
        if type == 'P':
            user = OpenModelica_WS.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('openmodelica_download_2017.html',
                        context, context_instance=ci)
            else:
                user = user[0]
        name = user.name
        purpose = user.purpose
        year = '17'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_openmodelica_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_openmodelica_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('openmodelica_download_2017.html', context, ci)
    context['message'] = ''
    return render_to_response('openmodelica_download_2017.html', context, ci)


def create_openmodelica_workshop_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_OMW2017Pcertificate'
        download_file_name = 'OMW2017Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key = name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]




###############################################################################
# OpenFOAM Symposium 2016
###############################################################################

def openfoam_symposium_feedback_2016(request):
    context = {}
    ci = RequestContext(request)
    form = FeedBackForm()
    questions = Question.objects.filter(purpose='OFSC2016')
    if request.method == 'POST':
        form = FeedBackForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                FeedBack.objects.get(email=data['email'].strip(), purpose='OFSC2016')
                context['message'] = 'You have already submitted the feedback. You can download your certificate.'
                return render_to_response('openfoam_symposium_download_2016.html', context, ci)
            except FeedBack.DoesNotExist:
                feedback = FeedBack()
                feedback.name = data['name'].strip()
                feedback.email = data['email'].strip()
                feedback.purpose = 'OFSC2016'
                feedback.submitted = True
                feedback.save()
                for question in questions:
                    answered = request.POST.get('{0}'.format(question.id), None)
                    answer = Answer()
                    answer.question = question
                    answer.answer = answered.strip()
                    answer.save()
                    feedback.answer.add(answer)
                    feedback.save()
                context['message'] = ''
                return render_to_response('openfoam_symposium_download_2016.html', context, ci)

    context['form'] = form
    context['questions'] = questions

    return render_to_response('openfoam_symposium_feedback_2016.html', context, ci)


def openfoam_symposium_download_2016(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/openfoam_symposium_template_2016/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = OpenFOAM_Symposium_participant_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('openfoam_symposium_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = OpenFOAM_Symposium_speaker_2016.objects.filter(email=email, paper=paper)
                if user:
                    user = [user[0]]
            else:
                user = OpenFOAM_Symposium_speaker_2016.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('openfoam_symposium_download_2016.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('openfoam_symposium_download_2016.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.paper
        name = user.name
        purpose = user.purpose
        year = '16'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_openfoam_symposium_certificate_2016(certificate_path, details, qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_openfoam_symposium_certificate_2016(certificate_path, details,
                    qrcode, type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('openfoam_symposium_download_2016.html', context, ci)
    context['message'] = ''
    return render_to_response('openfoam_symposium_download_2016.html', context, ci)


def create_openfoam_symposium_certificate_2016(certificate_path, name, qrcode, type, paper, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_OFSC2016Pcertificate'
            download_file_name = 'OFSC2016Pcertificate.pdf'
        elif type == 'A':
            template = 'template_OFSC2016Acertificate'
            download_file_name = 'OFSC2016Acertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


###############################################################################
# Scilab Internship Certificate
###############################################################################


def fossee_internship_cerificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fossee_internship_cerificate_template/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('project_title', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Internship_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('fossee_internship_cerificate_download.html', context, context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = Internship_participant.objects.filter(email=email, paper=project_title, internship_project_duration=internship_project_duration, student_edu_detail=student_edu_detail, student_institute_detail=student_institute_detail, superviser_name_detail=superviser_name_detail)
                if user:
                    user = [user[0]]
            else:
                user = Internship_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('fossee_internship_cerificate_download.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('fossee_internship_cerificate_download.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.project_title
        name = user.name
        purpose = user.purpose
        internship_project_duration = user.internship_project_duration
        student_edu_detail = user.student_edu_detail
        student_institute_detail=user.student_institute_detail
        superviser_name_detail=user.superviser_name_detail
        year = '16'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fossee_internship_cerificate(certificate_path, details, qrcode, type, paper, internship_project_duration,
                student_edu_detail, student_institute_detail, superviser_name_detail, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'Verify at: http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fossee_internship_cerificate(certificate_path, details, qrcode, type, paper,
                          internship_project_duration, student_edu_detail, student_institute_detail, superviser_name_detail, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no, counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fossee_internship_cerificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fossee_internship_cerificate_download.html', context, ci)


def create_fossee_internship_cerificate(
      certificate_path, name, qrcode,
      wtype, paper, internship_project_duration, student_edu_detail,
      student_institute_detail, superviser_name_detail,
      workshop, file_name):
    error = False
    try:
        download_file_name = None
        year = internship_project_duration.split()[2]
        if wtype == 'P':
            template = 'template_FIC2016Pcertificate'
            download_file_name = 'FIC2016Pcertificate.pdf'
        elif wtype == 'A':
            template = 'template_FIC2016Acertificate'
            if year == '2018':
              template = 'template_FIC2018Acertificate'
            download_file_name = 'FIC{0}Acertificate.pdf'.format(year)

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if wtype == 'P':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        elif wtype == 'A':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper,
                    internship_project_duration=internship_project_duration,
                    student_edu_detail=student_edu_detail,
                    student_institute_detail=student_institute_detail,
                    superviser_name_detail=superviser_name_detail)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                                                          wtype, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def fossee_internship16_cerificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fossee_internship16_cerificate_template/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('project_title', None)
        workshop = None
        email = request.POST.get('email').strip()
        type = request.POST.get('type')
        if type == 'P':
            user = Internship16_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('fossee_internship16_cerificate_download.html', context, context_instance=ci)
            else:
                user = user[0]
        elif type == 'A':
            if paper:
                user = Internship16_participant.objects.filter(email=email, paper=project_title, internship_project_duration=internship_project_duration, student_edu_detail=student_edu_detail, student_institute_detail=student_institute_detail, superviser_name_detail=superviser_name_detail)
                if user:
                    user = [user[0]]
            else:
                user = Internship16_participant.objects.filter(email=email)
            if not user:
                context["notregistered"] = 1
                return render_to_response('fossee_internship16_cerificate_download.html', context, context_instance=ci)
            if len(user) > 1:
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('fossee_internship16_cerificate_download.html', context, context_instance=ci)
            else:
                user = user[0]
                paper = user.project_title
        name = user.name
        purpose = user.purpose
        internship_project_duration = user.internship_project_duration
        student_edu_detail = user.student_edu_detail
        student_institute_detail=user.student_institute_detail
        superviser_name_detail=user.superviser_name_detail
        year = '16'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fossee_internship_cerificate(certificate_path, details, qrcode, type, paper, internship_project_duration,
                student_edu_detail, student_institute_detail, superviser_name_detail, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fossee_internship_cerificate(certificate_path, details, qrcode, type, paper,
                          internship_project_duration, student_edu_detail, student_institute_detail, superviser_name_detail, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no, counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fossee_internship16_cerificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fossee_internship16_cerificate_download.html', context, ci)


def create_fossee_internship16_cerificate(certificate_path, name, qrcode, type, paper, internship_project_duration, student_edu_detail, student_institute_detail, superviser_name_detail, workshop, file_name):
    error = False
    try:
        download_file_name = None
        if type == 'P':
            template = 'template_FIC2016Pcertificate'
            download_file_name = 'FIC2016Pcertificate.pdf'
        elif type == 'A':
            template = 'template_FIC2016Acertificate'
            download_file_name = 'FIC2016Acertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if type == 'P':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        elif type == 'A':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, paper=paper,
                    internship_project_duration=internship_project_duration,
                    student_edu_detail=student_edu_detail,
                    student_institute_detail=student_institute_detail,
                    superviser_name_detail=superviser_name_detail)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

# def python_workshop_download(request):
#     return render_to_response("python_workshop_download.html")


@csrf_exempt
def python_workshop_feedback(request):
   return render_to_response('python_workshop_feedback.html')

@csrf_exempt
def python_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/python_workshop_template/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        format = request.POST.get('format','iscp')
        ws_date = request.POST.get('ws_date').split('-')
        ws_date[1] = calendar.month_name[int(ws_date[1])]
        ws_date.reverse()
        ws_date = ' '.join(ws_date)
        paper = None
        workshop = None
        if type == 'P':
            if format=='iscp':
                user = Python_Workshop.objects.filter(email=email, ws_date=ws_date)
            elif format=='sel':
                user = Python_Workshop_BPPy.objects.filter(email=email, purpose=format, ws_date=ws_date)
            elif format=='P2W':
                user = Python_Workshop_adv.objects.filter(email=email, purpose=format, ws_date=ws_date)
            else:
                user = Python_Workshop_BPPy.objects.filter(email=email, ws_date=ws_date)
            if not user:
                context["notregistered"] = 1
                return render_to_response('python_workshop_download.html',
                        context, context_instance=ci)
            else:
                user = user[0]
        if user.paper == 'F':
            context["failed"] = 1
            return render_to_response('python_workshop_download.html',
                        context, context_instance=ci)
        name = user.name
        college = user.college
        purpose = user.purpose
        ws_date = user.ws_date
        paper = user.paper
        is_coordinator = user.is_coordinator
        year = ws_date.split()[-1][2:]
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_python_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name, college, ws_date, is_coordinator,format)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_python_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name, college, ws_date, is_coordinator,format)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('python_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('python_workshop_download.html', context, ci)

def create_python_workshop_certificate(certificate_path, name, qrcode, type, paper, workshop, file_name, college, ws_date, is_coordinator=False,format='iscp'):
    error = False
    err = None
    try:
        download_file_name = None
        if format=='iscp': # use templates based on 3day, 2day or 1day workshop
            if is_coordinator:
                template = 'coordinator_template_PWS2017Pcertificate'
            else:
                template = 'template_PWS2017Pcertificate'
        elif format=='sel':
            template = '3day_template_self_certificate'
        elif format=='P2W':
            if is_coordinator:
                template = '2day_coordinator_template_PWS2017Pcertificate'
            else:
                template = '2day_template_PWS2017Pcertificate'
        else:
            if is_coordinator:
                template = '3day_coordinator_template_PWS2017Pcertificate'
            else:
                template = '3day_template_PWS2017Pcertificate'

        download_file_name = 'PWS%sPcertificate.pdf' % ws_date.split()[-1]
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'], qr_code=qrcode, college=college, paper=paper, ws_date=ws_date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


@csrf_exempt
def scipy_feedback_2017(request):
   return render_to_response('scipy_feedback_2017.html')

@csrf_exempt
def scipy_download_2017(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2017/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        attendee_type = request.POST.get('type')
        user = Scipy_2017.objects.filter(email=email, attendee_type=attendee_type)
        if not user:
            context["notregistered"] = 1
            return render_to_response('scipy_download_2017.html', context, context_instance=ci)
        elif len(user) > 1:
            context["duplicate"] = True
            return render_to_response('scipy_download_2017.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        purpose = user.purpose
        paper = user.paper
        year = '17'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')


        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_certificate_2017(certificate_path, details, qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                #context['error'] = False
                return certificate[0]
                #render_to_response( 'scipy_download_2017.html', context)
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_certificate_2017(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0] #render(request, 'scipy_download_2017.html')

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download_2017.html', context, ci)
    context['message'] = ''
    return render_to_response('scipy_download_2017.html', context, ci)


@csrf_exempt
def create_scipy_certificate_2017(certificate_path, name, qrcode, attendee_type, paper, workshop, file_name):
    error = False
    try:
        template = 'template_SPC2017%scertificate' % attendee_type
        download_file_name = 'SPC2017%scertificate.pdf' % attendee_type
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if attendee_type == 'P' or attendee_type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                        serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, attendee_type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


#NCCPS_2018 Starts here

@csrf_exempt
def nccps_feedback_2018(request):
   return render_to_response('nccps_feedback_2018.html')


@csrf_exempt
def nccps_download_2018(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/nccps_template_2018/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        attendee_type = request.POST.get('type')
        user = NCCPS_2018.objects.filter(email=email, attendee_type=attendee_type)
        if not user:
            context["notregistered"] = 1
            return render_to_response('nccps_download_2018.html', context, context_instance=ci)
        elif len(user) > 1:
            context["duplicate"] = True
            return render_to_response('nccps_download_2018.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        purpose = user.purpose
        paper = user.paper
        year = '18'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')


        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_nccps_certificate_2018(certificate_path, details, qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                #context['error'] = False
                return certificate[0]
                #render_to_response( 'scipy_download_2017.html', context)
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_nccps_certificate_2018(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0] #render(request, 'scipy_download_2017.html')

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('nccps_download_2018.html', context, ci)
    context['message'] = ''
    return render_to_response('nccps_download_2018.html', context, ci)


@csrf_exempt
def create_nccps_certificate_2018(certificate_path, name, qrcode, attendee_type, paper, workshop, file_name):
    error = False
    try:
        template = 'template_NCCPS2018%scertificate' % attendee_type
        download_file_name = 'NCCPS2018%scertificate.pdf' % attendee_type
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if attendee_type == 'P' or attendee_type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                        serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, attendee_type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

#NCCPS 2018 Ends Here



#Scipy India 2018 Starts here

@csrf_exempt
def scipy_feedback_2018(request):
   return render_to_response('scipy_feedback_2018.html')


@csrf_exempt
def scipy_download_2018(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2018/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        attendee_type = request.POST.get('type')
        user = Scipy_2018.objects.filter(email=email, attendee_type=attendee_type)
        if not user:
            context["notregistered"] = 1
            return render_to_response('scipy_download_2018.html', context, context_instance=ci)
        elif len(user) > 1:
            context["duplicate"] = True
            return render_to_response('scipy_download_2018.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        purpose = user.purpose
        paper = user.paper
        year = '18'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')


        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_certificate_2018(certificate_path, details, qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_certificate_2018(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download_2018.html', context, ci)
    context['message'] = ''
    return render_to_response('scipy_download_2018.html', context, ci)


@csrf_exempt
def create_scipy_certificate_2018(certificate_path, name, qrcode, attendee_type, paper, workshop, file_name):
    error = False
    try:
        template = 'template_SPC2018%scertificate' % attendee_type
        download_file_name = 'SPC2018%scertificate.pdf' % attendee_type
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if attendee_type == 'P' or attendee_type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                        serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, attendee_type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

#Scipy India 2018 Ends Here

@csrf_exempt
def contact(request):
    """
This view function is used to submit contact form, It used Google's reCAPTCHA validation
"""

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            from_email = form.cleaned_data['email']
            ws_date = form.cleaned_data['date']
            category = form.cleaned_data['category']
            subject = form.cleaned_data['subject']
            message = form.cleaned_data['message']
            msg = "Name : {0} \n Workshop Date:{1} \n Category:{2} \n Message:{3}".format(name,ws_date,category,message)
            recaptcha_response = request.POST.get('g-recaptcha-response')
            url = 'https://www.google.com/recaptcha/api/siteverify'
            values = {
                      'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                      'response': recaptcha_response
                      }
            data = urllib.urlencode(values)
            req =  urllib2.Request(url, data=data)
            response = urllib2.urlopen(req)
            result = json.load(response)
            if result['success']:
                done = sending_emails.send_email(subject,from_email,msg)
                if done:
                    return HttpResponse('We have received your message and would like to thank you for writing to us. We will reply by email as soon as possible.')
                else:
                    return HttpResponse('Email your query/issue to  certificates[at]fossee[dot]in')
            else:
                return render(request,'contact_us.html',{'form':form})
        else:
            return render(request,'contact_us.html',{'form':form})
    else:
        form = ContactForm()
    return render(request,'contact_us.html',{'form':form})

@csrf_exempt
def st_feedback_2019(request):
   return render_to_response('scilab_st_feedback_2019.html')

@csrf_exempt
def st_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        format = request.POST.get('format', 'scilab')
        ws_date = request.POST.get('ws_date').split('-')
        ws_date[1] = calendar.month_name[int(ws_date[1])]
        ws_date.reverse()
        ws_date = ' '.join(ws_date)
        paper = None
        workshop = None
        organiser = 'IIT Bombay'
        if format=='scilab':
       	    user = Scilab_Workshop_2019.objects.filter(email=email, ws_date=ws_date)
            if user:
                organiser = user[0].organiser
                organiser = organiser.replace('&', 'and')
        else:
            user = Python_Workshop_BPPy.objects.filter(email=email, ws_date=ws_date)
        if not user:
            context["notregistered"] = 1
            return render_to_response('st_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        if user.paper == 'F':
            context["failed"] = 1
            return render_to_response('st_workshop_download.html',
                        context, context_instance=ci)
        name = user.name
        college = user.college
        college = college.replace('&', 'and')
        purpose = user.purpose
        ws_date = user.ws_date
        paper = user.paper
        is_coordinator = user.is_coordinator
        year = ws_date.split()[-1][2:]
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_st_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name, college, ws_date,
                    organiser, is_coordinator,format)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_st_workshop_certificate(certificate_path, details,
                    qrcode, type, paper, workshop, file_name, college, ws_date,
                    organiser, is_coordinator,format)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('st_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('st_workshop_download.html', context, ci)


def create_st_workshop_certificate(certificate_path, name, qrcode, type, paper,
                                   workshop, file_name, college, ws_date,
                                   organiser='IIT Bombay',
                                   is_coordinator=False,format='scilab'):
    error = False
    err = None
    try:
        download_file_name = None
        if format=='scilab': # use templates based on workshop
            if is_coordinator:
                template = 'template_STT'
            else:
                template = 'template_STT'
            if ws_date == '04 May 2019':
                template = 'template_STT4thmay'
        else:
            if is_coordinator:
                template = '3day_coordinator_template_PWS2017Pcertificate'
                if ws_date == '25 May 2019':
                    template = 'template_STTPyCoord'
                    bg = 'bg25'
                if ws_date == '08 June 2019':
                    template = 'template_STTPyCoord'
                    bg = 'bg8'
            else:
                template = '3day_template_PWS2017Pcertificate'

        download_file_name = 'PWS%sPcertificate.pdf' % ws_date.split()[-1]
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if ws_date == '04 May 2019' and format == 'scilab':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    organiser=organiser,
                    serial_key=name['serial_key'], qr_code=qrcode,
                    college=college, paper=paper, ws_date=ws_date)
        elif (ws_date == '08 June 2019' or ws_date == '25 May 2019') and format == 'py19':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode, bg=bg,
                    college=college)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode,
                    college=college, paper=paper, ws_date=ws_date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def fellowship2019_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fellowship2019/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Fellow2019.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('fellowship2019_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        start_date = user.start_date
        end_date = user.end_date
        internship_project_duration = '\hspace{3} {0} \hspace{2} to \hspace{2} {1}'.format(start_date, end_date, '{0.02cm}', '{0.15cm}')
        student_institute_detail=(user.institute).title()
        student_institute_detail = student_institute_detail.replace('&', 'and')
        worked_on = user.title
        worked_on = worked_on.replace('&', 'and')
        year = '19'
        id =  int(user.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fellowship2019_certificate(certificate_path,
                    details, qrcode, internship_project_duration,
                    student_institute_detail, file_name, worked_on)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fellowship2019_certificate(certificate_path,
                    details, qrcode, internship_project_duration,
                    student_institute_detail, file_name, worked_on)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fellowship2019_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fellowship2019_certificate_download.html', context, ci)


def create_fellowship2019_certificate(certificate_path, details, qrcode,
        internship_project_duration, student_institute_detail, file_name, worked_on):
    error = False
    try:
        template = 'template_fellow2019Pcertificate'
        download_file_name = 'FEL2019Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                internship_project_duration=internship_project_duration,
                student_institute_detail=student_institute_detail,
                worked_on = worked_on)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]


def osdag2019_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/osdag2019/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Osdag2019.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('osdag2019_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        year = '19'
        id =  int(user.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_osdag2019_certificate(certificate_path,
                          details, qrcode, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'https://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_osdag2019_certificate(certificate_path,
                    details, qrcode, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('osdag2019_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('osdag2019_certificate_download.html', context, ci)


def create_osdag2019_certificate(certificate_path, details, qrcode, file_name):
    error = False
    try:
        template = 'template_osdag2019Pcertificate'
        download_file_name = 'OSD2019Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]


def pymain_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = Pymain.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('st_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        organiser = user.organiser
        college = user.college
        college = college.replace('&', 'and')
        organiser = organiser.replace('&', 'and')
        purpose = user.purpose
        ws_date = user.date
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_pythonmain_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, organiser, college, ws_date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_pythonmain_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, organiser, college, ws_date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('pythonmain_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('pythonmain_workshop_download.html', context, ci)


def create_pythonmain_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, organiser, college, ws_date):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_STTPyMain'

        download_file_name = 'PWS%sPcertificate.pdf' % ws_date.split()[-1]
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                organiser=organiser, serial_key=name['serial_key'],
                qr_code=qrcode, college=college)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def linuxcoord_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = Linuxcoord.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('linuxcoord_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        college = user.college
        college = college.replace('&', 'and')
        purpose = user.purpose
        ws_date = user.date
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_linuxcoord_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, ws_date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_linuxcoord_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, ws_date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('linuxcoord_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('linuxcoord_workshop_download.html', context, ci)


def create_linuxcoord_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, ws_date):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_linuxcoord'

        download_file_name = 'PWS%sPcertificate.pdf' % ws_date.split()[-1]
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, college=college)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def esimcoord_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = Esimcoord.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('esimcoord_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        college = user.college
        college = college.replace('&', 'and')
        purpose = user.purpose
        ws_date = user.date
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esimcoord_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, ws_date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esimcoord_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, ws_date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('esimcoord_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esimcoord_workshop_download.html', context, ci)


def create_esimcoord_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, ws_date):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_esimcoord'

        download_file_name = 'PWS%sPcertificate.pdf' % ws_date.split()[-1]
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, college=college)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def scilabsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = ScilabSupport.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('scilabsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_scilabsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_scilabsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('scilabsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('scilabsupport_workshop_download.html', context, ci)


def create_scilabsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_scilabstaff'

        download_file_name = 'PWS2019Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def pythonsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = PythonSupport.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('pythonsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_pythonsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_pythonsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('pythonsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('pythonsupport_workshop_download.html', context, ci)


def create_pythonsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_pythonstaff'

        download_file_name = 'PWS2019Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def linuxsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = LinuxSupport.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('linuxsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_linuxsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_linuxsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('linuxsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('linuxsupport_workshop_download.html', context, ci)


def create_linuxsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_linuxstaff'

        download_file_name = 'PWS2019Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def rsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        rerun = request.POST.get('rerun', 0)
        user = RSupport.objects.filter(email=email, rerun=rerun)
        if not user:
            context["notregistered"] = 1
            return render_to_response('rsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '19'
        date = user.date
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_rsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role, date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_rsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role, date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('rsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('rsupport_workshop_download.html', context, ci)


def create_rsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role, date):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_rstaff'

        download_file_name = 'PWS2019Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'], date=date,
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def cppsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = CPPSupport.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('cppsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_cppsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_cppsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('cppsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('cppsupport_workshop_download.html', context, ci)


def create_cppsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_cppstaff'

        download_file_name = 'CWS2020Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def esimsupport_workshop_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    paper = None
    workshop = None
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        user = EsimSupport.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('esimsupport_workshop_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esimsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esimsupport_workshop_certificate(certificate_path, details,
                    qrcode, type, file_name, college, rcid, role)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('esimsupport_workshop_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esimsupport_workshop_download.html', context, ci)


def create_esimsupport_workshop_certificate(certificate_path, name, qrcode, type,
        file_name, college, rcid, role):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_esimstaff'

        download_file_name = 'PWS2019Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def eqfellowship2019_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fellowship2019/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = EqFellow2019.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('eqfellowship2019_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        student_institute_detail=user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        worked_on = user.floss
        worked_on = worked_on.replace('&', 'and')
        year = '19'
        id =  int(user.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_eqfellowship2019_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name, worked_on)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_eqfellowship2019_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name, worked_on)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('eqfellowship2019_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('eqfellowship2019_certificate_download.html', context, ci)


def create_eqfellowship2019_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name, worked_on):
    error = False
    try:
        template = 'template_eqfellow2019Pcertificate'
        download_file_name = 'FEL2019Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                student_institute_detail=student_institute_detail,
                worked_on = worked_on)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]

#Scipy India 2019 Starts here

@csrf_exempt
def scipy_feedback_2019(request):
   return render_to_response('scipy_feedback_2019.html')


@csrf_exempt
def scipy_download_2019(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2019/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        attendee_type = request.POST.get('type')
        user = Scipy_2019.objects.filter(email=email, attendee_type=attendee_type)
        if not user:
            context["notregistered"] = 1
            return render_to_response('scipy_download_2019.html', context, context_instance=ci)
        elif len(user) > 1:
            context["duplicate"] = True
            return render_to_response('scipy_download_2019.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        purpose = user.purpose
        paper = user.paper
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')


        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_certificate_2019(certificate_path, details, qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_certificate_2019(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_download_2019.html', context, ci)
    context['message'] = ''
    return render_to_response('scipy_download_2019.html', context, ci)


@csrf_exempt
def create_scipy_certificate_2019(certificate_path, name, qrcode, attendee_type, paper, workshop, file_name):
    error = False
    try:
        template = 'template_SPC2019%scertificate' % attendee_type
        download_file_name = 'SPC2019%scertificate.pdf' % attendee_type
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if attendee_type == 'P' or attendee_type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                        serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, attendee_type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

#Scipy India 2019 Ends Here
def animation_contribution_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/animation/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        topic = request.POST.get('topic', None)
        user = AnimationContribution.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('animation_contribution_certificate_download.html', context, context_instance=ci)
        elif len(user) > 1 and topic is None:
            context["multicontribution"] = 2
            context["email"] = email
            context["contributions"] = user.values_list('name', flat=True)
            return render_to_response('animation_contribution_certificate_download.html', context, context_instance=ci)
        else:
            if topic is None:
                user = user[0]
            else:
                user = user.get(name=topic)
        name = (user.student).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        contribution = user.name
        contribution_name = (contribution).replace('&', 'and')
        date = user.date

        year = str(user.year)[:2]
        id =  int(user.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_animation_contribution_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    contribution_name, date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_animation_contribution_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    contribution_name, date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('animation_contribution_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('animation_contribution_certificate_download.html', context, ci)


def create_animation_contribution_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name, contribution_name, date):
    error = False
    try:
        template = 'template_animationCcertificate'
        download_file_name = 'FAC1920Ccertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                student_institute_detail=student_institute_detail,
                contribution_name=contribution_name, date=date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def animation_internship_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/animation/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = AnimationInternship.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('animation_internship_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.student).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        internship = user.name
        internship_name = (internship).replace('&', 'and')
        duration = user.duration

        year = str(user.year)[:2]
        id =  int(user.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_animation_internship_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    internship_name, duration)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_animation_internship_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    internship_name, duration)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('animation_internship_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('animation_internship_certificate_download.html', context, ci)


def create_animation_internship_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name, internship_name, duration):
    error = False
    try:
        template = 'template_animationIcertificate'
        download_file_name = 'FAC1920Icertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                student_institute_detail=student_institute_detail,
                internship_name=internship_name, duration=duration)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]


def animation_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/animation/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = AnimationParticipant.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('animation_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = 'FAC'
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        workshop = user.animationworkshop_set.all()[0]
        workshop_name = (workshop.name).replace('&', 'and')
        workshop_venue = (workshop.venue).replace('&', 'and')
        duration = workshop.no_of_days
        date = workshop.date

        year = '19'
        id =  int(user.id) + int(workshop.id)
        _type = 'P'
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_animation_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    workshop_name, workshop_venue, duration, date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_animation_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    workshop_name, workshop_venue, duration, date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('animation_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('animation_certificate_download.html', context, ci)


def create_animation_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name, workshop_name, workshop_venue,
        duration, date):
    error = False
    try:
        template = 'template_animationPcertificate'
        download_file_name = 'FAC2019Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                student_institute_detail=student_institute_detail,
                workshop_name=workshop_name, workshop_venue=workshop_venue,
                duration=duration, date=date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]


def foss_workshop_test_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/foss_workshop_test_template/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        type = request.POST.get('type', 'P')
        foss = request.POST.get('foss')
        user = FOSSWorkshopTest.objects.filter(email=email, foss=foss)
        if not user:
            context["notregistered"] = 1
            return render_to_response('foss_workshop_test_download.html',
                        context, context_instance=ci)
        else:
            user = user[0]
        name = user.name.strip()
        grade = user.grade.strip()
        purpose = user.purpose.strip()
        year = '19'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_foss_workshop__test_certificate(
                    certificate_path, details, qrcode, type, file_name, foss, grade)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_foss_workshop_test_certificate(certificate_path,
                    details, qrcode, type, file_name, foss, grade)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=None,
                            paper=None, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('foss_workshop_test_download.html',
                                      context, ci)
    context['message'] = ''
    return render_to_response('foss_workshop_test_download.html', context, ci)


def create_foss_workshop_test_certificate(certificate_path, name, qrcode, type,
        file_name, foss, grade):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_test'

        download_file_name = 'FWT2020Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'],
                qr_code=qrcode, foss=foss, grade=grade)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def winter_internship_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/winter-internship/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Wintership.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('winter_internship_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = 'WIC'
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        topic = user.topic
        topic = topic.replace('&', 'and')
        start_date = user.start_date
        end_date = user.end_date

        year = '19'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_wintership_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    topic, start_date, end_date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_wintership_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name,
                    topic, start_date, end_date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('winter_internship_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('winter_internship_certificate_download.html', context, ci)


def create_wintership_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name, topic, start_date, end_date):
    error = False
    try:
        template = 'templateWI'
        download_file_name = 'WIC2019Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail,
                topic=topic, start_date=start_date, end_date=end_date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]


def fdp_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/FDP/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = FDP.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('fdp_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = 'FD0'
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')

        year = '20'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fdp_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fdp_certificate(certificate_path,
                    details, qrcode, student_institute_detail, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fdp_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fdp_certificate_download.html', context, ci)


def create_fdp_certificate(certificate_path, details, qrcode,
        student_institute_detail, file_name):
    error = False
    try:
        template = 'templateFDP'
        download_file_name = 'FDP2020Pcertificate.pdf'

        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:

        error = True
    return [None, error]

def intern20_certificate_download(request):
    return fellow20_certificate_download(request, kind='intern')

def fellow20_certificate_download(request, kind='fellow'):
    context = {'kind': kind}
    if kind == 'intern':
        context['heading'] = 'INTERNSHIP'
    else:
        context['heading'] = 'FELLOWSHIP'

    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fellow20/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Fellow2020.objects.filter(email=email, _type=kind)
        if not user:
            context["notregistered"] = 1
            return render_to_response('fellow20_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        topic = (user.title).replace('&', 'and')
        start_date = user.start_date
        end_date = user.end_date
        mode = user.mode
        mode_def = user.mode_def

        year = '20'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fellow20_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, mode, mode_def, file_name, kind)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fellow20_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, mode, mode_def, file_name, kind)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fellow20_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fellow20_certificate_download.html', context, ci)


def create_fellow20_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, start_date, end_date, mode, mode_def,
        file_name, kind):
    error = False
    try:
        if kind == 'fellow':
            template = 'template20'
            download_file_name = 'FEL2020Pcertificate.pdf'
        elif kind == 'intern':
            template = 'templateI20'
            download_file_name = 'INT2020Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, topic=topic, mode=mode,
                start_date=start_date, end_date=end_date, mode_def=mode_def)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def python_certification_download(request):
    context = {'years': years, 'months': months}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/python_workshop_template/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        month = request.POST.get('month')
        year = int(request.POST.get('year'))
        user = PythonCertification.objects.filter(email=email, month=month, year=year)
        if not user:
            context["notregistered"] = 1
            return render_to_response('python_certification_download.html',
                                       context, context_instance=ci)
        else:
            user = user[0]
            if user.grade == 'F':
                context["failed"] = 1
                return render_to_response('python_workshop_download.html',
                                           context, context_instance=ci)
        _type = 'P'
        name = user.name
        institute = user.institute
        institute = institute.replace('&', 'and')
        purpose = user.purpose
        grade = user.grade
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_python_certificate(certificate_path, details,
                    qrcode, _type, grade, file_name, institute, month, year)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_python_certificate(certificate_path, details,
                    qrcode, _type, grade, file_name, institute, month, year)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('python_certification_download.html', context, ci)
    context['message'] = ''
    return render_to_response('python_certification_download.html', context, ci)


def create_python_certificate(certificate_path, name, qrcode, _type, grade,
        file_name, institute, month, year):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_certification'
        download_file_name = 'PCC{0}Pcertificate.pdf'.format(year)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'], qr_code=qrcode,
                institute=institute, grade=grade, month=month, year=year)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def openfoam_certificate_download(request):
    context = {'years': years, 'months': months}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/openfoam_symposium_template_2016/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='OFM')
        if not user:
            context["notregistered"] = 1
            return render_to_response('openfoam_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_openfoam_certificate(certificate_path, details,
                    qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_openfoam_certificate(certificate_path, details,
                    qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('openfoam_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('openfoam_certificate_download.html', context, ci)


def create_openfoam_certificate(certificate_path, name, qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = None
        template = 'template_OFM'
        download_file_name = 'OFM2020Pcertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def synfig_hackathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/syn-hackathon/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = SynfigHackathon.objects.filter(email=email, purpose='SYH')
        if not user:
            context["notregistered"] = 1
            return render_to_response('synfig_hackathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        first_name = user.first_name
        last_name = user.last_name
        name = '{0} {1}'.format(first_name, last_name)
        ctype = user.ctype
        position = user.position
        team = user.team
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_synfig_hackathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_synfig_hackathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('synfig_hackathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('synfig_hackathon_certificate_download.html', context, ci)


def create_synfig_hackathon_certificate(certificate_path, details, qrcode, _type,
                                        ctype, team, position, file_name):
    error = False
    err = None
    try:
        download_file_name = 'SYH2020certificate.pdf'
        if ctype == 'champ':
            template = 'template_ch'
        elif ctype == 'conso':
            template = 'template_co'
        elif ctype == 'recog':
            template = 'template_reco'
        else:
            template = 'template_pa'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if ctype == 'champ':
            content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team,
                position=position)
        else:
            content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def mapathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/mapathon/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Mapathon.objects.filter(email=email, purpose='MAP')
        if not user:
            context["notregistered"] = 1
            return render_to_response('mapathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        team = user.team
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_mapathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_mapathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('mapathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('mapathon_certificate_download.html', context, ci)


def mapathon2_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/mapathon2/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Mapathon.objects.filter(email=email, purpose='MP2')
        if not user:
            context["notregistered"] = 1
            return render_to_response('mapathon2_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        team = user.team
        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_mapathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_mapathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, team, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('mapathon2_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('mapathon2_certificate_download.html', context, ci)

def create_mapathon_certificate(certificate_path, details, qrcode, _type,
                                ctype, team, file_name):
    error = False
    err = None
    try:
        download_file_name = 'MAP20222certificate.pdf'
        if ctype == 'champ':
            template = 'template_ch'
        elif ctype == 'recog':
            template = 'template_reco'
        elif ctype == 'ment':
            template = 'template_ment'
        else:
            template = 'template_pa'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, team=team)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def hackathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/hackathon/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = ScilabHackathon.objects.filter(email=email, purpose='SCH')
        if not user:
            context["notregistered"] = 1
            return render_to_response('hackathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        interfaced = user.interfaced
        ctype = user.ctype
        team = user.team
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_hackathon_certificate(certificate_path, details,
                    qrcode, _type, interfaced, ctype, team, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_hackathon_certificate(certificate_path, details,
                    qrcode, _type, interfaced, ctype, team, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('hackathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('hackathon_certificate_download.html', context, ci)


def create_hackathon_certificate(certificate_path, details, qrcode, _type,
                                 interfaced, ctype, team, file_name):
    error = False
    err = None
    try:
        download_file_name = None
        if ctype == 'champ':
            template = 'template_ch'
        elif ctype == 'conso':
            template = 'template_co'
        else:
            template = 'template_pa'
        download_file_name = 'SCIH2020certificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team,
                interfaced=interfaced)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def vlabappre_certificate_download(request):
    if request.method == 'POST':
        return rappre_certificate_download(request)
    context= {}
    ci = RequestContext(request)
    return render_to_response('vlab_certificate_download.html', context, ci)


def rappre_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/st_workshop_template/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        foss = request.POST.get('foss').strip()
        user = RAppre.objects.filter(email=email, foss=foss, purpose='RAP')
        if foss == 'R':
            template = 'rappre_certificate_download.html'
        else:
            template = 'vlab_certificate_download.html'
        if not user:
            context["notregistered"] = 1
            return render_to_response(template,
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        institute = user.institute.replace('&', 'and')
        foss = user.foss
        date = user.date
        purpose = user.purpose
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_rappre_certificate(certificate_path, details,
                    qrcode, _type, institute, foss, date, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_rappre_certificate(certificate_path, details,
                    qrcode, _type, institute, foss, date, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(template, context, ci)
    context['message'] = ''
    return render_to_response('rappre_certificate_download.html', context, ci)


def create_rappre_certificate(certificate_path, details, qrcode, _type,
                              institute, foss, date, file_name):
    error = False
    err = None
    try:
        if foss == 'R':
            template = 'template_r_appre'
        else:
            template = 'template_vlab'
        download_file_name = 'RAPP2021certificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=institute, foss=foss, date=date)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def scipy_all_download(request, year="2020"):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2019/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        year = request.POST.get('year', None)
        context['year'] = year
        workshop = None
        email = request.POST.get('email').strip()
        attendee_type = request.POST.get('type')
        if paper:
            user = SciPyAll.objects.filter(email=email,
                    attendee_type=attendee_type, year=year, paper=paper)
        else:
            user = SciPyAll.objects.filter(email=email,
                    attendee_type=attendee_type, year=year)
        if not user:
            context["notregistered"] = 1
            return render_to_response('scipy_all_download.html', context, context_instance=ci)
        elif len(user) > 1:
            if attendee_type == 'W' or attendee_type == 'A':
                context['user_papers'] = user
                context['v'] = 'paper'
                return render_to_response('scipy_all_download.html', context, context_instance=ci)
            context["duplicate"] = True
            return render_to_response('scipy_all_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        purpose = user.purpose
        paper = user.paper
        yr = year[2:]
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, yr, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        template = 'template_SPC%s%scertificate' % (year, attendee_type)
        download_file_name = 'SPC%s%scertificate.pdf' % (year, attendee_type)
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_all_certificate(
                certificate_path, details, qrcode, attendee_type, paper,
                workshop, file_name, template, download_file_name
            )
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_all_certificate(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name,
                    template, download_file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('scipy_all_download.html', context, ci)
    context['message'] = ''
    context['year'] = year
    return render_to_response('scipy_all_download.html', context, ci)


@csrf_exempt
def create_scipy_all_certificate(certificate_path, name, qrcode, attendee_type, paper, workshop, file_name,
                                 template, download_file_name):
    error = False
    try:
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if attendee_type == 'P' or attendee_type == 'T':
            content_tex = content.safe_substitute(name=name['name'].title(),
                    serial_key=name['serial_key'], qr_code=qrcode)
        else:
            content_tex = content.safe_substitute(name=name['name'].title(),
                        serial_key=name['serial_key'], qr_code=qrcode, paper=paper)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path, attendee_type, file_name)

        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def ardsupport_workshop_download(request):
    foss = 'Arduino'
    template = 'template_ardstaff'
    html_template = 'ardsupport_workshop_download.html'
    year = '2021'
    return support_workshop_all_download(request, foss, template,
                                         html_template, year)

def support_workshop_all_download(request, foss, template, html_template, year):
    context = {}
    err = ""
    ci = RequestContext(request)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        _type = request.POST.get('type', 'P')
        user = SupportAll.objects.filter(email=email, foss=foss, year=year)
        if not user:
            context["notregistered"] = 1
            return render_to_response(html_template, context, context_instance=ci)
        else:
            user = user[0]
        cur_path = os.path.dirname(os.path.realpath(__file__))
        certificate_path = '{0}/st_workshop_template/'.format(cur_path)
        paper = None
        workshop = None
        name = user.name
        rcname = user.rcname
        rcid = user.rcid
        role = user.role
        foss = user.foss
        college = rcname.replace('&', 'and')
        purpose = user.purpose
        year = '21'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_support_all_workshop_certificate(certificate_path,
                    details, qrcode, _type, file_name, college, rcid, role, foss,
                    template)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_support_all_workshop_certificate(certificate_path,
                    details, qrcode, _type, file_name, college, rcid, role, foss,
                    template)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, workshop=workshop,
                            paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(html_template, context, ci)
    context['message'] = ''
    return render_to_response(html_template, context, ci)

def create_support_all_workshop_certificate(certificate_path, name, qrcode,
        _type, file_name, college, rcid, role, foss, template):
    error = False
    err = None
    try:
        download_file_name = None
        template = template

        download_file_name = 'WSS2020Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=name['name'].title(),
                serial_key=name['serial_key'], foss=foss,
                qr_code=qrcode, rcname=college, rcid=rcid, role=role)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def complex_fluids_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scipy_template_2019/'.format(cur_path)

    if request.method == 'POST':
        paper = request.POST.get('paper', None)
        workshop = None
        email = request.POST.get('email').strip()
        email = email.lower()
        attendee_type = request.POST.get('type')
        if paper:
            user = ComplexFluids.objects.filter(email__iexact=email,
                    attendee_type=attendee_type, year='2020', paper=paper)
        else:
            user = ComplexFluids.objects.filter(email__iexact=email,
                    attendee_type=attendee_type, year='2020')
        if not user:
            context["notregistered"] = 1
            return render_to_response('complex_fluids_download.html', context, context_instance=ci)
        elif len(user) > 1:
            if attendee_type == 'O' or attendee_type == 'A':
                context['user_papers'] = user
                context['v'] = 'paper'+attendee_type
                return render_to_response('complex_fluids_download.html', context, context_instance=ci)
            context["duplicate"] = True
            return render_to_response('complex_fluids_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = user.name
        email = user.email
        email = email.lower()
        purpose = user.purpose
        paper = user.paper
        paper = paper.replace('&', 'and')
        year = '20'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, attendee_type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        template = 'template_CFC2020%scertificate' % attendee_type
        download_file_name = 'CFC2020%scertificate.pdf' % attendee_type
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key, 'email' : email}
            certificate = create_scipy_all_certificate(
                certificate_path, details, qrcode, attendee_type, paper,
                workshop, file_name, template, download_file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key, 'email': email}
            certificate = create_scipy_all_certificate(certificate_path, details,
                    qrcode, attendee_type, paper, workshop, file_name,
                    template, download_file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email, serial_no=serial_no,
                            counter=1, workshop=workshop, paper=paper, serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('complex_fluids_download.html', context, ci)
    context['message'] = ''
    return render_to_response('complex_fluids_download.html', context, ci)


def python_certified_students(request):
    students = PythonCertification.objects.all().order_by('-id')
    return render(request,'certified.html', {'students': students})

def certified_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="certified.csv"'

    writer = csv.writer(response)
    students = PythonCertification.objects.all().order_by('-id')
    writer.writerow(['name', 'email', 'grade', 'month', 'year'])
    for student in students:
        writer.writerow([student.name, student.email, student.grade,
            student.month, student.year])
    return response


def esim_marathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/esim/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = EsimMarathon.objects.filter(email=email, purpose='EMC')
        if not user:
            context["notregistered"] = 1
            return render_to_response('esim_marathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        circuit = user.circuit
        circuit = circuit.replace('&', 'and')
        college = user.college
        college = college.replace('&', 'and')
        ctype = user.ctype
        purpose = user.purpose
        year = '21'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('esim_marathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esim_marathon_certificate_download.html', context, ci)


def esim_marathon_2022_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/esim22/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = EsimMarathon2022.objects.filter(email=email, purpose='EM2')
        if not user:
            context["notregistered"] = 1
            return render_to_response('esim_marathon_2022_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        circuit = user.circuit
        circuit = circuit.replace('&', 'and')
        college = user.college
        college = college.replace('&', 'and')
        ctype = user.ctype
        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('esim_marathon_2022_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esim_marathon_2022_certificate_download.html', context, ci)


def esim_marathon_2025_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/esim25/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = EsimMarathon2022.objects.filter(email=email, purpose='EM5')
        if not user:
            context["notregistered"] = 1
            return render_to_response('esim_marathon_2025_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        circuit = user.circuit
        circuit = circuit.replace('&', 'and')
        college = user.college
        college = college.replace('&', 'and')
        ctype = user.ctype
        purpose = user.purpose
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_esim_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('esim_marathon_2025_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('esim_marathon_2025_certificate_download.html', context, ci)

def create_esim_marathon_certificate(certificate_path, details, qrcode, _type,
                                     circuit, ctype, college, file_name):
    error = False
    err = None
    try:
        download_file_name = None
        if ctype == 'O':
            template = 'template_o'
        elif ctype == 'E':
            template = 'template_e'
        elif ctype == 'V':
            template = 'template_v'
        elif ctype == 'M':
            template = 'template_m'
        else:
            template = 'template_g'
        download_file_name = 'ESMPcertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, college=college,
                circuit=circuit)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def intern24_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern24/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email, year='2024')
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern24_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        ar = ''
        position = ''
        foss = user.foss
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        topic = (user.title).replace('&', 'and')
        if foss == 'esim':
            if mode == 'I':
                ar = 'an'
                position = 'Intern'
            elif mode == 'T':
                ar = 'a'
                position = 'Teaching Assistant'

        year = '24'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern24_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern24_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern24_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern24_certificate_download.html', context, ci)


def create_intern24_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, ar, position,
        file_name):
    error = False
    try:
        bg = 'bg{}.png'.format(foss.strip())
        template = 'template'
        if foss.strip() == 'sli':
            template = 'templateSum'
        if foss.strip() == 'sti':
            template = 'templateSti'
        if foss.strip() == 'icfoss':
            template = 'templateic'
        download_file_name = 'INT2024Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, title=topic, ar=ar,
                position=position, bg=bg, mode_def=mode_def, mode=mode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def intern21_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern21/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern21_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        topic = (user.title).replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        foss = user.foss

        year = '21'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern21_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern21_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern21_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern21_certificate_download.html', context, ci)

def intern23_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern23/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email, year='2023')
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern23_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        ar = ''
        position = ''
        foss = user.foss
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        topic = (user.title).replace('&', 'and')
        if foss == 'esim':
            if mode == 'I':
                ar = 'an'
                position = 'Intern'
            elif mode == 'T':
                ar = 'a'
                position = 'Teaching Assistant'

        year = '23'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern23_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern23_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern23_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern23_certificate_download.html', context, ci)


def create_intern23_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, ar, position,
        file_name):
    error = False
    try:
        bg = 'bg{}.png'.format(foss.strip())
        template = 'template'
        if foss.strip() == 'sli':
            template = 'templateSum'
        if foss.strip() == 'sti':
            template = 'templateSti'
        download_file_name = 'INT2023Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, title=topic, ar=ar,
                position=position, bg=bg, mode_def=mode_def, mode=mode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]

def intern22_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern22/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email, year='2022')
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern22_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        ar = ''
        position = ''
        foss = user.foss
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        topic = (user.title).replace('&', 'and')
        if foss == 'esim':
            if mode == 'I':
                ar = 'an'
                position = 'Intern'
            elif mode == 'T':
                ar = 'a'
                position = 'Teaching Assistant'

        year = '22'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern22_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern22_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern22_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern22_certificate_download.html', context, ci)


def create_intern22_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, ar, position,
        file_name):
    error = False
    try:
        bg = 'bg{}.png'.format(foss.strip())
        if foss == 'eim':
            template = 'template'
        else:
            template = 'template-intern'
        download_file_name = 'INT2022Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, title=topic, ar=ar,
                position=position, bg=bg, mode_def=mode_def, mode=mode)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

def create_intern21_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, file_name):
    error = False
    try:
        bg = 'bg{}.png'.format(foss.strip())
        template = 'template'
        download_file_name = 'INT2021Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, title=topic, mode=mode,
                bg=bg, mode_def=mode_def)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

def fellow21_certificate_download(request):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/fellow21/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Fellow2021.objects.filter(email=email)
        if not user:
            context["notregistered"] = 1
            return render_to_response('fellow21_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        topic = (user.title).replace('&', 'and')
        start_date = user.start_date
        end_date = user.end_date

        year = '21'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fellow21_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fellow21_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('fellow21_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('fellow21_certificate_download.html', context, ci)


def create_fellow21_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, start_date, end_date, file_name):
    error = False
    try:
        template = 'template20'
        download_file_name = 'FEL2021Pcertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, topic=topic,
                start_date=start_date, end_date=end_date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

def fellow26_certificate_download(request, year='2026'):
    return fellow22_certificate_download(request, '2026')

def fellow25_certificate_download(request, year='2025'):
    return fellow22_certificate_download(request, '2025')

def fellow24_certificate_download(request, year='2024'):
    return fellow22_certificate_download(request, '2024')

def fellow23_certificate_download(request, year='2023'):
    return fellow22_certificate_download(request, '2023')

def fellow22_certificate_download(request, year='2022'):
    context = {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    if year == '2023':
        certificate_path = '{0}/fellow23/'.format(cur_path)
        template = 'fellow23_certificate_download.html'
    elif year == '2024':
        certificate_path = '{0}/fellow24/'.format(cur_path)
        template = 'fellow24_certificate_download.html'
    elif year == '2025':
        certificate_path = '{0}/fellow25/'.format(cur_path)
        template = 'fellow25_certificate_download.html'
    elif year == '2026':
        certificate_path = '{0}/fellow26/'.format(cur_path)
        template = 'fellow26_certificate_download.html'
    else:
        certificate_path = '{0}/fellow22/'.format(cur_path)
        template = 'fellow22_certificate_download.html'

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Fellow2021.objects.filter(email=email, year=year)
        if not user:
            context["notregistered"] = 1
            return render_to_response(template, context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        topic = (user.title).replace('&', 'and')
        start_date = user.start_date
        end_date = user.end_date
        foss = user.foss
        how = user.how
        mode = user.mode
        weeks = user.weeks
        exellence = user.exellence

        syear = year[2:4]
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, syear, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_fellow22_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, file_name, foss, year, how, mode, weeks,
                    exellence)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_fellow22_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    start_date, end_date, file_name, foss, year, how, mode,
                    weeks, exellence)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response(template, context, ci)
    context['message'] = ''
    return render_to_response(template, context, ci)


def create_fellow22_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, start_date, end_date, file_name, foss,
        year, how, mode, weeks=8, exellence=False):
    error = False
    try:
        if foss.strip() == 'Osdag':
            bg = 'osdag.png'
        if foss.strip() == 'Esim' and year == '2023':
            bg = 'esim.png'
        elif foss.strip() == 'Jmol':
            bg = 'jmol.png'
        elif foss.strip() == 'OpenFOAM':
            bg = 'openfoam.png'
        elif foss.strip() == 'FOCAL':
            bg = 'focal.png'
        elif foss.strip() == 'Python':
            bg = 'python.png'
        elif foss.strip() == 'foss':
            bg = 'foss.png'
        if year == '2024':
            bg = 'foss24png'
        if year == '2025':
            bg = foss
        if year == '2026':
            logo =  '../logos/{}.png'.format(foss.strip().lower())
            print(exellence)
            if exellence:
                bg = 'bge.png'
            else:
                bg = 'bg.png'
        template = 'template'
        download_file_name = 'FELPcertificate.pdf'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, topic=topic,
                start_date=start_date, end_date=end_date, bg=bg, how=how,
                mode=mode, weeks=weeks, logo=logo, year=year)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        print(e)
        error = True
    return [None, error]


def python_hackathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/py-hackathon/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = PythonHackathon.objects.filter(email=email, purpose='PYH')
        if not user:
            context["notregistered"] = 1
            return render_to_response('python_hackathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name 
        ctype = user.ctype
        if ctype == 'champ':
            text = 'is recognised as a CHAMPION'
        elif ctype == 'parti':
            text = 'has successfully participated'

        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_python_hackathon_certificate(certificate_path, details,
                    qrcode, _type, text, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_python_hackathon_certificate(certificate_path, details,
                    qrcode, _type, text, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('python_hackathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('python_hackathon_certificate_download.html', context, ci)


def create_python_hackathon_certificate(certificate_path, details, qrcode, _type,
                                        text, file_name):
    error = False
    err = None
    try:
        download_file_name = 'PYH2022certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, text=text)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def mixed_signal_marathon_2022_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/marathon/mixed-signals/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = MixedSignal.objects.filter(email=email, year='2022', purpose='MSM')
        if not user:
            context["notregistered"] = 1
            return render_to_response('mixed_signal_marathon_2022_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        circuit = user.circuit
        circuit = circuit.replace('&', 'and')
        college = user.college
        college = college.replace('&', 'and')
        ctype = user.ctype
        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_mixed_signal_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_mixed_signal_marathon_certificate(certificate_path, details,
                    qrcode, _type, circuit, ctype, college, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('mixed_signal_marathon_2022_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('mixed_signal_marathon_2022_certificate_download.html', context, ci)


def create_mixed_signal_marathon_certificate(certificate_path, details, qrcode, _type,
                                     circuit, ctype, college, file_name):
    error = False
    err = None
    try:
        download_file_name = 'MSMPcertificate.pdf'
        template = 'template'
        if ctype == 'Outstanding':
            bg = 'bgO.jpg'
        elif ctype == 'Excellent':
            bg = 'bgE.jpg'
        elif ctype == 'Very Good':
            bg = 'bgV.jpg'
        elif ctype == 'Mentoring':
            bg = 'bgA.jpg'
        else:
            bg = 'bgG.jpg'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, institute=college,
                circuit=circuit, category=ctype, bg=bg)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]

def open_source_workshop_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/open_source_workshop/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = OpenSourceWorkshop.objects.filter(email=email, purpose='OSW')
        if not user:
            context["notregistered"] = 1
            return render_to_response('open_source_workshop_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        institute = user.institute
        institute = institute.replace('&', 'and')
        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_open_source_workshop_certificate(certificate_path, details,
                    qrcode, institute, file_name, _type)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_open_source_workshop_certificate(certificate_path, details,
                    qrcode, institute, file_name, _type)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('open_source_workshop_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('open_source_workshop_certificate_download.html', context, ci)


def create_open_source_workshop_certificate(certificate_path, details, qrcode, institute, file_name, _type):
    error = False
    err = None
    try:
        download_file_name = 'OSWPcertificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def mapathon2023_certificate_download(request, year='2023'):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/mapathon23/'.format(cur_path)
    if year == '2024':
        purpose = 'MP4'
        template = 'mapathon2024_certificate_download.html'
    elif year == '2025':
        purpose = 'MP5'
        template = 'mapathon2025_certificate_download.html'
    else:
        purpose = 'MP3'
        template = 'mapathon2023_certificate_download.html'
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Mapathon2023.objects.filter(email=email, purpose=purpose)
        if not user:
            context["notregistered"] = 1
            return render_to_response(template, context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        team = user.team
        ctype = user.ctype
        purpose = user.purpose
        institute = user.institute
        syear = year[2:]
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, syear, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_mapathon2023_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name, year, institute)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_mapathon2023_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name, year, institute)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(template, context, ci)
    context['message'] = ''
    return render_to_response(template, context, ci)


def create_mapathon2023_certificate(certificate_path, details, qrcode, _type,
                                     team, ctype, file_name, year, institute):
    error = False
    err = None
    template = None
    try:
        if year == '2023':
            if ctype == 'C':
                template = 'template_c'
            elif ctype == 'W':
                template = 'template_w'
            elif ctype == 'P':
                template = 'template_p'
            elif ctype == 'M':
                template = 'template_m'
            elif ctype == 'S' :
                template = 'template_s'
            download_file_name = 'MP3{0}certificate.pdf'.format(ctype)
        if year == '2024':
            if ctype == 'C':
                template = 'template_c4'
            elif ctype == 'W':
                template = 'template_w4'
            elif ctype == 'P':
                template = 'template_p4'
            download_file_name = 'MP4{0}certificate.pdf'.format(ctype)
        if year == '2025':
            if ctype == 'C':
                template = 'template_c5'
            elif ctype == 'W':
                template = 'template_w5'
            elif ctype == 'P':
                template = 'template_p5'
            elif ctype == 'M':
                template = 'template_m5'
            download_file_name = 'MP4{0}certificate.pdf'.format(ctype)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        team = team.replace('_', ' ').title()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team, institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        print(e)
        error = True
    return [None, error]


def all_india_animation_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/all-india-animation/'.format(cur_path)
    print("1")
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = AllIndiaAnimation.objects.filter(email=email, purpose='AIA')
        if not user:
            context["notregistered"] = 1
            return render_to_response('all_india_animation_certificate_download.html',
                                       context, context_instance=ci)
        print("2")
        user = user[0]
        _type = 'P'
        name = user.name
        team = user.team
        ctype = user.ctype
        purpose = user.purpose
        year = '22'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_all_india_animation_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_all_india_animation_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('all_india_animation_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('all_india_animation_certificate_download.html', context, ci)


def create_all_india_animation_certificate(certificate_path, details, qrcode, _type,
                                     team, ctype, file_name):
    error = False
    err = None
    template = None
    position = None
    try:
        if ctype == 'W1' or ctype == 'W2' or ctype == 'W3':
            template = 'template_w'
        elif ctype == 'P':
            template = 'template_p'
        if ctype == 'W1':
            position = '1st'
        if ctype == 'W2':
            position = '2nd'
        if ctype == 'W3':
            position = '3rd'
        download_file_name = 'AIA{0}certificate.pdf'.format(ctype)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()

        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team,
                position=position)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def openfoam_hackathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/openfoam-hackathon/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = OpenfoamHackathon.objects.filter(email=email, purpose='OFH')
        if not user:
            context["notregistered"] = 1
            return render_to_response('openfoam_hackathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        position = user.position
        purpose = user.purpose
        institute = user.institute
        year = '23'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_openfoam_hackathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, institute, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_openfoam_hackathon_certificate(certificate_path, details,
                    qrcode, _type, ctype, institute, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('openfoam_hackathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('openfoam_hackathon_certificate_download.html', context, ci)


def create_openfoam_hackathon_certificate(certificate_path, details, qrcode, _type,
                                          ctype, institute, position, file_name):
    error = False
    err = None
    try:
        download_file_name = 'OFH2023certificate.pdf'
        if ctype == 'champ':
            template = 'template_ch'
        elif ctype == 'conso':
            template = 'template_co'
        elif ctype == 'recog':
            template = 'template_reco'
        else:
            template = 'template_pa'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        if ctype == 'champ':
            content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=institute.title(), position=position)
        else:
            content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=institute.title())
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


#############################################################################
def arduino_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/arduino/'.format(cur_path)
    schools = Arduino.objects.values_list('institute', 'sname').distinct()
    context['schools'] = schools
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Arduino.objects.filter(email=email, purpose='ADC')
        if not user:
            context["notregistered"] = 1
            return render_to_response('arduino_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        institute = user.institute
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_arduino_workshop_certificate(certificate_path, details,
                    qrcode, _type, institute, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_arduino_workshop_certificate(certificate_path, details,
                    qrcode, _type, institute, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('arduino_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('arduino_certificate_download.html', context, ci)


def create_arduino_workshop_certificate(certificate_path, details, qrcode, _type,
                               institute, file_name):
    error = False
    err = None
    try:
        download_file_name = 'ADC2024certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode,
            institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def arduino_day_certificate_download(request, year='2025'):
    context= {}
    err = ""
    ci = RequestContext(request)
    context['year'] = year
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/arduino/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        users = Arduino.objects.filter(email=email, year=int(year))
        if not users:
            context["notregistered"] = 1
            return render_to_response('arduino_day_certificate_download.html',
                                       context, context_instance=ci)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zip_file:
            for user in users:
                _type = 'P'
                name = user.name
                purpose = user.purpose
                if purpose == 'ASS':
                    sctype = "School"
                elif purpose == 'ACC':
                    sctype = "College"
                elif purpose == 'ACN':
                    sctype = "College"
                elif purpose == 'AHP':
                    sctype = 'for participating in'
                elif purpose == 'AHN':
                    sctype = 'in recognition of their Notable Contribution to'
                elif purpose == 'AHC':
                    sctype = 'for being the Champion of'
                elif purpose == 'AHW':
                    sctype = 'for being a Winner of '
                institute = user.institute
                date = user.date
                y = year[2:]
                id =  int(user.id)
                hexa = hex(id).replace('0x','').zfill(6).upper()
                serial_no = '{0}{1}{2}{3}'.format(purpose, y, hexa, _type)
                serial_key = (hashlib.sha1(serial_no)).hexdigest()
                file_name = '{0}{1}'.format(user.name,id)
                file_name = file_name.replace('.', '')
                file_name = file_name.replace(' ', '')

                try:
                    old_user = Certificate.objects.get(email=email, serial_no=serial_no)
                    qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
                    details = {'name': name, 'serial_key': old_user.short_key}
                    certificate = create_arduino_day_workshop_certificate(certificate_path, details,
                            qrcode, _type, institute, file_name, year, date, sctype, zip_file, purpose)
                    if not certificate[1]:
                        old_user.counter = old_user.counter + 1
                        old_user.save()
                        #return certificate[0]
                except Certificate.DoesNotExist:
                    uniqueness = False
                    num = 5
                    while not uniqueness:
                        present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                        if not present:
                            short_key = serial_key[0:num]
                            uniqueness = True
                        else:
                            num += 1
                    qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
                    details = {'name': name,  'serial_key': short_key}
                    certificate = create_arduino_day_workshop_certificate(certificate_path, details,
                            qrcode, _type, institute, file_name, year, date, sctype, zip_file, purpose)
                    if not certificate[1]:
                            certi_obj = Certificate(name=name, email=email,
                                    serial_no=serial_no, counter=1,
                                    serial_key=serial_key, short_key=short_key)
                            certi_obj.save()
                            #return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('arduino_day_certificate_download.html', context, ci)
        else:
            buffer.seek(0)
            response = HttpResponse(buffer.getvalue(), content_type="application/zip")
            response['Content-Disposition'] = 'attachment; filename="certificates.zip"'
            return response

    context['message'] = ''
    return render_to_response('arduino_day_certificate_download.html', context, ci)


def create_arduino_day_workshop_certificate(certificate_path, details, qrcode, _type,
                               institute, file_name, year, date, sctype, zip_file, purpose):
    error = False
    err = None
    try:
        download_file_name = 'ADC30WScertificate.pdf'
        if year == '2026':
            if purpose == 'ACC' or purpose == 'ASS':
                template = 'template26'
            elif purpose =='ACN':
                template = 'template26N'
            elif purpose in ['AHP', 'AHN', 'AHC', 'AHW']:
                template = 'templateH'
        else:
            template = 'templatev'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, date=date,
            institute=institute, year=year, sctype=sctype)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            filename = os.path.basename(pdf.name)
            zip_file.writestr(filename, pdf.read())
            #response = HttpResponse(content_type='application/pdf')
            #response['Content-Disposition'] = 'attachment; \
            #        filename=%s' % (download_file_name)
            #response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            #return [response, False]
            return [None, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def vit_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/vit/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Vit.objects.filter(email=email, purpose='VIT')
        if not user:
            context["notregistered"] = 1
            return render_to_response('vit_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        cyear = user.year
        foss = user.foss
        dates = user.dates
        if cyear == '2025':
            year = '25'
        else:
            year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_vit_certificate(certificate_path, details,
                    qrcode, _type, file_name, cyear, foss, dates)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_vit_certificate(certificate_path, details,
                    qrcode, _type, file_name, cyear, foss, dates)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('vit_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('vit_certificate_download.html', context, ci)


def create_vit_certificate(certificate_path, details, qrcode, _type, file_name,
                           year, foss, dates):
    error = False
    err = None
    try:
        if year == '2025':
            download_file_name = 'VIT2025certificate.pdf'
            template = 'template_g'
        else:
            download_file_name = 'VIT2024certificate.pdf'
            template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, foss=foss, dates=dates)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def nfdp_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/nfdp/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Nfdp.objects.filter(email=email, purpose='NFP')
        if not user:
            context["notregistered"] = 1
            return render_to_response('nfdp_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        institute = user.institute
        district = user.district
        state = user.state
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_nfdp_certificate(certificate_path, details,
                                                 institute, state,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_nfdp_certificate(certificate_path, details,
                                                 institute, state,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('nfdp_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('nfdp_certificate_download.html', context, ci)


def create_nfdp_certificate(certificate_path, details, institute,
                             state, qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'NFP2024certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            institute=institute, state=state,
            serial_key=details['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def ffdp_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/ffdp/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Ffdp.objects.filter(email=email, purpose='FFP')
        if not user:
            context["notregistered"] = 1
            return render_to_response('ffdp_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        institute = user.institute
        district = user.district
        state = user.state
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_nfdp_certificate(certificate_path, details,
                                                 institute, state,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_nfdp_certificate(certificate_path, details,
                                                 institute, state,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('ffdp_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('ffdp_certificate_download.html', context, ci)


def gis_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/gis/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Gisfellow.objects.filter(email=email, purpose='GIS')
        print(user)
        if not user:
            context["notregistered"] = 1
            return render_to_response('gis_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        salutation = user.salutation
        name = user.name
        roll_no = user.roll_no
        title = user.title
        purpose = encoder(user.purpose)
        institute = user.institute
        state = user.state
        start_date = user.start_date
        end_date = user.end_date
        kind = user.kind
        months = user.months
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(roll_no,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_gis_certificate(certificate_path, details, salutation,
                                                 institute, state, 
                                                 title, start_date, end_date,
                                                 kind, months, roll_no, qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_gis_certificate(certificate_path, details, salutation,
                                                 institute, state,
                                                 title, start_date, end_date,
                                                 kind, months, roll_no, qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('gis_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('gis_certificate_download.html', context, ci)

def encoder(s):
    s = s.encode('ascii', 'ignore')
    return s

def create_gis_certificate(certificate_path, details, salutation, institute,
                           state, title, start_date, end_date, kind, months, roll_no,
                           qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'GIS2024certificate.pdf'
        if kind == 'fellow':
            template = 'ftemplate'
        else:
            template = 'itemplate'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(salutation=encoder(salutation),
                name=encoder(details['name'].title()), institute=encoder(institute),
                state=encoder(state), title=encoder(title), start_date=encoder(start_date),
                end_date=encoder(end_date), months=encoder(months), roll_no=encoder(roll_no),
                serial_key=encoder(details['serial_key']), qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def animate_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/animate/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Animate.objects.filter(email=email, purpose='ANI')
        if not user:
            context["notregistered"] = 1
            return render_to_response('animate_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        position = user.position
        purpose = user.purpose
        title = user.title
        theme = user.theme
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_animate_certificate(certificate_path, details,
                    qrcode, _type, ctype, title, theme, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_animate_certificate(certificate_path, details,
                    qrcode, _type, ctype, title, theme, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('animate_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('animate_certificate_download.html', context, ci)


def create_animate_certificate(certificate_path, details, qrcode, _type,
                                        ctype, title, theme, position, file_name):
    error = False
    err = None
    try:
        download_file_name = 'ANI2024certificate.pdf'
        if ctype == 'AP':
            template = 'template_ap'
        elif ctype == 'SP':
            template = 'template_sp'
        else:
            template = 'template_p'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode,
            title=title, position=position, theme=theme)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def arduino_workshop_st_certificate_download(request):
    if request.method == 'POST':
        return arduino_workshop_certificate_download(request)
    ci = RequestContext(request)
    return render_to_response('arduino_workshop_st_certificate_download.html', {}, ci)

def arduino_workshop_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/arduino_workshop/'.format(cur_path)
    html_template = 'arduino_workshop_certificate_download.html'
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        purpose = request.POST.get('purpose', 'ADW').strip()
        user = ArduinoWorkshop.objects.filter(email=email, purpose=purpose)
        if purpose == 'ADS':
            html_template = 'arduino_workshop_st_certificate_download.html'
        if not user:
            context["notregistered"] = 1
            return render_to_response(html_template, context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        institute = user.institute
        date = user.date
        workshop = user.workshop
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_arduino_workshops_certificate(certificate_path, details,
                    qrcode, _type, institute, date, workshop, file_name, purpose)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_arduino_workshops_certificate(certificate_path, details,
                    qrcode, _type, institute, date, workshop, file_name, purpose)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(html_template, context, ci)
    context['message'] = ''
    return render_to_response(html_template, context, ci)


def create_arduino_workshops_certificate(certificate_path, details, qrcode, _type,
                               institute, date, workshop, file_name, purpose):
    error = False
    err = None
    try:
        download_file_name = 'ADW2024certificate.pdf'
        if purpose == 'ADS':
            template = 'template_st'
        else:
            template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, workshop=workshop,
            institute=institute, date=date)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def create_iot_hackathon_certificate(certificate_path, details, institute,
                             status, roll_no, qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'OHI2024certificate.pdf'
        if status == 'C':
            template = 'template_h'
        elif status == 'W':
            template = 'template_w'
        else:
            template = 'template_p'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            institute=institute, roll_no=roll_no,
            serial_key=details['serial_key'], qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def iot_hackathon_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/iot/'.format(cur_path)
    if request.method == 'POST':
        roll_no = request.POST.get('roll_no').strip()
        user = Iot.objects.filter(roll_no=roll_no, purpose='IOT')
        if not user:
            context["notregistered"] = 1
            return render_to_response('iot_hackathon_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        institute = user.institute
        roll_no = user.roll_no
        status = user.status
        year = '24'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format('iot_certificate', id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=roll_no, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_iot_hackathon_certificate(certificate_path, details,
                                                 institute, status, roll_no,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_iot_hackathon_certificate(certificate_path, details,
                                                 institute, status, roll_no,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=roll_no,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('iot_hackathon_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('iot_hackathon_certificate_download.html', context, ci)


def gis_insight_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/gis/insight/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='INS')
        if not user:
            context["notregistered"] = 1
            return render_to_response('gis_insight_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        email = user.email
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_gis_insight_certificate(certificate_path, details,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_gis_insight_certificate(certificate_path, details,
                                                 qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('gis_insight_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('gis_insight_certificate_download.html', context, ci)


def create_gis_insight_certificate(certificate_path, details,
                           qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'GIS2024certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(), 
                serial_key=encoder(details['serial_key']), qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def women_day_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/womensday/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='WMD')
        if not user:
            context["notregistered"] = 1
            return render_to_response('women_day_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        email = user.email
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_women_day_certificate(certificate_path, details,
                                                       qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_women_day_certificate(certificate_path, details,
                                                       qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('women_day_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('women_day_certificate_download.html', context, ci)


def create_women_day_certificate(certificate_path, details,
                                qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'WMD2025certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(), 
                serial_key=encoder(details['serial_key']), qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def desktop_competition_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/dac/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='DAC')
        if not user:
            context["notregistered"] = 1
            return render_to_response('desktop_competition_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        email = user.email
        institute = user.institute
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_desktop_competition_certificate(certificate_path, details,
                                                       qrcode, institute, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_desktop_competition_certificate(certificate_path, details,
                                                       qrcode, institute, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('desktop_competition_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('desktop_competition_certificate_download.html', context, ci)


def create_desktop_competition_certificate(certificate_path, details,
                                qrcode, institute, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'DAC2025certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(), 
                serial_key=encoder(details['serial_key']), qr_code=qrcode,
                institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def scsh_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/scsh/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Scsh.objects.filter(email=email, purpose='SCS')
        if not user:
            context["notregistered"] = 1
            return render_to_response('scsh_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        place = user.place
        purpose = user.purpose
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_scsh_certificate(certificate_path, details,
                    qrcode, _type, ctype, place, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_scsh_certificate(certificate_path, details,
                    qrcode, _type, ctype, place, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('scsh_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('scsh_certificate_download.html', context, ci)


def create_scsh_certificate(certificate_path, details, qrcode, _type,
                            ctype, place, file_name):
    error = False
    err = None
    try:
        download_file_name = 'SCS2025certificate.pdf'
        template = 'template_{0}'.format(ctype)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode, place=place)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def intern25_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern25/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email, year='2025')
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern25_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        ar = ''
        position = ''
        foss = user.foss
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        start_date = user.start_date
        end_date = user.end_date
        topic = (user.title).replace('&', 'and')
        if foss == 'esim':
            if mode == 'I':
                ar = 'an'
                position = 'Intern'
            elif mode == 'T':
                ar = 'a'
                position = 'Teaching Assistant'

        year = '25'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern25_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name, start_date, end_date)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern25_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name, start_date, end_date)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern25_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern25_certificate_download.html', context, ci)


def create_intern25_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, ar, position,
        file_name, start_date, end_date):
    error = False
    logo = None
    try:
        bg = 'bg{}.png'.format(foss.strip())
        template = 'template'
        if foss.strip() == 'sli':
            template = 'templateSum'
        if foss.strip() == 'sti':
            template = 'templateSti'
        if foss.strip() == 'icfoss':
            template = 'templateic'
        if 'sliaut' in foss.strip():
            template = 'templatesliaut'
            bg = 'bgsliaut.png'
            logo =  '{}.png'.format(foss.strip().replace('sliaut', ''))
        if 'sliwin' in foss.strip():
            template = 'templatesliwin'
            bg = 'bgsliwin.png'
            logo =  '{}.png'.format(foss.strip().replace('sliwin', ''))
        download_file_name = 'INT2025Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, title=topic, ar=ar,
                position=position, bg=bg, mode_def=mode_def, mode=mode, logo=logo,
                start_date=start_date, end_date=end_date)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def intern26_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/intern26/'.format(cur_path)

    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Intern2021.objects.filter(email=email, year='2026')
        if not user:
            context["notregistered"] = 1
            return render_to_response('intern26_certificate_download.html', context, context_instance=ci)
        else:
            user = user[0]
        name = (user.name).title()
        purpose = user.purpose
        ar = ''
        position = ''
        foss = user.foss
        student_institute_detail = user.institute
        student_institute_detail = student_institute_detail.replace('&', 'and')
        mode = user.mode
        mode_def = user.mode_def
        start_date = user.start_date
        end_date = user.end_date
        topic = (user.title).replace('&', 'and')
        lyear = user.year
        weeks = user.weeks
        season = user.season
        if foss == 'esim':
            if mode == 'I':
                ar = 'an'
                position = 'Intern'
            elif mode == 'T':
                ar = 'a'
                position = 'Teaching Assistant'

        year = '26'
        _type = 'P'
        hexa = hex(user.id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email, user.id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_intern26_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name, start_date,
                    end_date, weeks, lyear, season)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_intern26_certificate(certificate_path,
                    details, qrcode, student_institute_detail, topic,
                    mode, mode_def, foss, ar, position, file_name,
                    start_date, end_date, weeks, lyear, season)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1, serial_key=serial_key,
                            short_key=short_key)
                    certi_obj.save()
                    return certificate[0]

        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            return render_to_response('intern26_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('intern26_certificate_download.html', context, ci)


def create_intern26_certificate(certificate_path, details, qrcode,
        student_institute_detail, topic, mode, mode_def, foss, ar, position,
        file_name, start_date, end_date, weeks, year, season):
    error = False
    logo = None
    try:
        bg = 'bg.png'
        template = 'template'
        logo =  '../logos/{}.png'.format(foss.strip().lower())
        download_file_name = 'INT2026Pcertificate.pdf'
        template_file = open('{0}{1}'.format\
                (certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode,
                institute=student_institute_detail, topic=topic,
                position=position, bg=bg, mode_def=mode_def, mode=mode, logo=logo,
                start_date=start_date, end_date=end_date, weeks=weeks,
                year=year, season=season)
        create_tex = open('{0}{1}.tex'.format\
                (certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        _type = 'P'
        return_value, err = _make_certificate_certificate(certificate_path, _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def hackathon2025_certificate_download(request, year='2025'):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/hackathon25/'.format(cur_path)
    if year == '2027':
        purpose = 'HK7'
        template = 'hackathon2027_certificate_download.html'
    elif year == '2026':
        purpose = 'HK6'
        template = 'hackathon2026_certificate_download.html'
    else:
        purpose = 'HK5'
        template = 'hackathon2025_certificate_download.html'
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Hackathon2025.objects.filter(email=email, purpose=purpose)
        if not user:
            context["notregistered"] = 1
            return render_to_response(template, context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        team = user.team
        ctype = user.ctype
        purpose = user.purpose
        institute = user.institute
        syear = year[2:]
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, syear, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_hackathon2025_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name, year, institute)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_hackathon2025_certificate(certificate_path, details,
                    qrcode, _type, team, ctype, file_name, year, institute)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(template, context, ci)
    context['message'] = ''
    return render_to_response(template, context, ci)


def create_hackathon2025_certificate(certificate_path, details, qrcode, _type,
                                     team, ctype, file_name, year, institute):
    error = False
    err = None
    template = None
    try:
        if year == '2025':
            if ctype == 'C':
                template = 'template_c5'
            elif ctype == 'W':
                template = 'template_w5'
            elif ctype == 'P':
                template = 'template_p5'
            elif ctype == 'M':
                template = 'template_m5'
            download_file_name = 'HK5{0}certificate.pdf'.format(ctype)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        team = team.replace('_', ' ').title()
        content_tex = content.safe_substitute(name=details['name'].title(),
                serial_key=details['serial_key'], qr_code=qrcode, team=team, institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        print(e)
        error = True
    return [None, error]


def animate_2025_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/animate_2025/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = Animate.objects.filter(email=email, purpose='AN5', year='2025')
        if not user:
            context["notregistered"] = 1
            return render_to_response('animate_2025_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        ctype = user.ctype
        position = user.position
        purpose = user.purpose
        title = user.title
        theme = user.theme
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_animate_2025_certificate(certificate_path, details,
                    qrcode, _type, ctype, title, theme, position, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_animate_2025_certificate(certificate_path, details,
                    qrcode, _type, ctype, title, theme, position, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('animate_2025_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('animate_2025_certificate_download.html', context, ci)


def create_animate_2025_certificate(certificate_path, details, qrcode, _type,
                                    ctype, title, theme, position, file_name):
    error = False
    err = None
    try:
        download_file_name = 'ANI2025certificate.pdf'
        if ctype == 'BA':
            template = 'template_bsc'
        else:
            template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
            serial_key=details['serial_key'], qr_code=qrcode,
            title=title, position=position, category=theme)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def cfd_workshop_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/cfd-workshop/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='CFW')
        if not user:
            context["notregistered"] = 1
            return render_to_response('cfd_workshop_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        email = user.email
        institute = user.institute
        institute = institute.replace('&', 'and')
        year = '25'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_cfd_workshop_certificate(certificate_path, details,
                                                       qrcode, _type, institute, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_cfd_workshop_certificate(certificate_path, details,
                                                       qrcode, _type, institute, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('cfd_workshop_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('cfd_workshop_certificate_download.html', context, ci)


def create_cfd_workshop_certificate(certificate_path, details,
                                qrcode, _type, institute, file_name):
    error = False
    err = None
    try:
        download_file_name = 'CFD2025certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(),
                institute=institute,
                serial_key=encoder(details['serial_key']), qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
        print(e)
    return [None, error]


def intern_list(request):
    interns = Intern2021.objects.filter(id__gt=1523)
    return render(request, 'list_interns.html', {'interns': interns})


def edit_intern(request, pk):
    student = get_object_or_404(Intern2021, pk=pk)
    if request.method == "POST":
        form = InternForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, "Details updated successfully")
            redirect(reverse('certificate:intern_list'))
    else:
        form = InternForm(instance=student)
    return render(request, 'edit_intern.html' , {'form': form})


def koha_workshop_certificate_download(request):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/koha/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = CertificateUser.objects.filter(email=email, purpose='KOH')
        if not user:
            context["notregistered"] = 1
            return render_to_response('koha_workshop_certificate_download.html',
                                       context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        purpose = user.purpose
        email = user.email
        year = '26'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_koha_workshop_certificate(certificate_path, details,
                                                       qrcode, _type, file_name)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_koha_workshop_certificate(certificate_path, details,
                                                       qrcode, _type, file_name)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response('koha_workshop_certificate_download.html', context, ci)
    context['message'] = ''
    return render_to_response('koha_workshop_certificate_download.html', context, ci)


def create_koha_workshop_certificate(certificate_path, details,
                                qrcode, _type, file_name):
    error = False
    err = None
    try:
        download_file_name = 'KOH2026certificate.pdf'
        template = 'template'
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(), 
                serial_key=encoder(details['serial_key']), qr_code=qrcode)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


def sfdp_esim_certificate_download(request):
    purpose = 'EFD'
    template = 'esim_sfdp_certificate_download.html'
    return sfdp_certificate_download(request, purpose, template)


def sfdp_cfd_certificate_download(request):
    purpose = 'DFD'
    template = 'cfd_sfdp_certificate_download.html'
    return sfdp_certificate_download(request, purpose, template)


def sfdp_certificate_download(request, purpose, html_template):
    context= {}
    err = ""
    ci = RequestContext(request)
    cur_path = os.path.dirname(os.path.realpath(__file__))
    certificate_path = '{0}/sfdp/'.format(cur_path)
    if request.method == 'POST':
        email = request.POST.get('email').strip()
        user = FDP.objects.filter(email=email, purpose=purpose)
        if not user:
            context["notregistered"] = 1
            return render_to_response(html_template, context, context_instance=ci)
        user = user[0]
        _type = 'P'
        name = user.name
        email = user.email
        institute_detail = user.institute
        institute_detail = institute_detail.replace('&', 'and')
        year = '26'
        id =  int(user.id)
        hexa = hex(id).replace('0x','').zfill(6).upper()
        serial_no = '{0}{1}{2}{3}'.format(purpose, year, hexa, _type)
        serial_key = (hashlib.sha1(serial_no)).hexdigest()
        file_name = '{0}{1}'.format(email,id)
        file_name = file_name.replace('.', '')
        if purpose == 'EFD':
           template = 'template_esim_{0}'.format(user.category)
        elif purpose == 'DFD':
           template = 'template_cfd_{0}'.format(user.category)
        try:
            old_user = Certificate.objects.get(email=email, serial_no=serial_no)
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(old_user.short_key)
            details = {'name': name, 'serial_key': old_user.short_key}
            certificate = create_sfdp_certificate(certificate_path, details,
                                                  qrcode, _type, file_name,
                                                  institute_detail, template)
            if not certificate[1]:
                old_user.counter = old_user.counter + 1
                old_user.save()
                return certificate[0]
        except Certificate.DoesNotExist:
            uniqueness = False
            num = 5
            while not uniqueness:
                present = Certificate.objects.filter(short_key__startswith=serial_key[0:num])
                if not present:
                    short_key = serial_key[0:num]
                    uniqueness = True
                else:
                    num += 1
            qrcode = 'http://fossee.in/certificates/verify/{0} '.format(short_key)
            details = {'name': name,  'serial_key': short_key}
            certificate = create_sfdp_certificate(certificate_path, details,
                                                  qrcode, _type, file_name,
                                                  institute_detail, template)
            if not certificate[1]:
                    certi_obj = Certificate(name=name, email=email,
                            serial_no=serial_no, counter=1,
                            serial_key=serial_key, short_key=short_key)
                    certi_obj.save()
                    return certificate[0]
        if certificate[1]:
            _clean_certificate_certificate(certificate_path, file_name)
            context['error'] = True
            context['err'] = certificate[0]
            return render_to_response(html_template, context, ci)
    context['message'] = ''
    return render_to_response(html_template, context, ci)


def create_sfdp_certificate(certificate_path, details,
                            qrcode, _type, file_name, institute, template):
    error = False
    err = None
    try:
        download_file_name = '{0}.pdf'.format(file_name)
        template_file = open('{0}{1}'.format(certificate_path, template), 'r')
        content = Template(template_file.read())
        template_file.close()
        content_tex = content.safe_substitute(name=details['name'].title(), 
                serial_key=encoder(details['serial_key']), qr_code=qrcode,
                institute=institute)
        create_tex = open('{0}{1}.tex'.format(certificate_path, file_name), 'w')
        create_tex.write(content_tex)
        create_tex.close()
        return_value, err = _make_certificate_certificate(certificate_path,
                _type, file_name)
        if return_value == 0:
            pdf = open('{0}{1}.pdf'.format(certificate_path, file_name) , 'r')
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; \
                    filename=%s' % (download_file_name)
            response.write(pdf.read())
            _clean_certificate_certificate(certificate_path, file_name)
            return [response, False]
        else:
            error = True
    except Exception, e:
        error = True
    return [None, error]


# ---------------------------------------------------------------------------
# Python workshop (ISCP PWS / basic P3W / advanced P2W) upload interface
# ---------------------------------------------------------------------------

def _python_ws_model(workshop):
    return {
        python_ws_upload.ISCP: Python_Workshop,
        python_ws_upload.BASIC: Python_Workshop_BPPy,
        python_ws_upload.ADVANCED: Python_Workshop_adv,
    }[workshop]


def _python_ws_date(date):
    # Same format python_workshop_download() builds: '24 February 2026'
    return '{0:02d} {1} {2}'.format(date.day, calendar.month_name[date.month],
                                    date.year)


def _save_python_ws_rows(model, rows):
    """Insert or update rows. Matches on email + purpose + ws_date +
    is_coordinator so re-uploading the same CSV updates marks instead of
    creating duplicates. Returns (created, updated)."""
    created = updated = 0
    # transaction.atomic is Django 1.6+; commit_on_success for older versions
    atomic = getattr(transaction, 'atomic', None) or transaction.commit_on_success
    with atomic():
        for row in rows:
            fields = dict((c, row[c]) for c in python_ws_upload.OUTPUT_COLUMNS)
            fields['is_coordinator'] = bool(fields['is_coordinator'])
            existing = model.objects.filter(
                email=fields['email'], purpose=fields['purpose'],
                ws_date=fields['ws_date'],
                is_coordinator=fields['is_coordinator'])
            if existing.exists():
                existing.update(**fields)
                updated += 1
            else:
                model.objects.create(**fields)
                created += 1
    return created, updated


def _python_ws_csv_response(rows, filename):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="{0}"'.format(
        filename)
    writer = csv.writer(response)
    writer.writerow(python_ws_upload.OUTPUT_COLUMNS)
    for row in rows:
        writer.writerow([
            unicode(row[c]).encode('utf-8')
            for c in python_ws_upload.OUTPUT_COLUMNS])
    return response


@staff_member_required
def python_workshop_upload(request):
    upload_form = PythonWorkshopUploadForm(prefix='upload')
    coord_form = PythonWorkshopCoordinatorForm(prefix='coord')
    context = {}

    if request.method == 'POST' and 'upload-submit' in request.POST:
        upload_form = PythonWorkshopUploadForm(request.POST, request.FILES,
                                               prefix='upload')
        if upload_form.is_valid():
            data = upload_form.cleaned_data
            ws_date = _python_ws_date(data['ws_date'])
            try:
                rows = python_ws_upload.process_csv(
                    data['csv_file'].read(), data['workshop'],
                    data['college'].strip(), ws_date)
            except python_ws_upload.UploadError as e:
                context['upload_error'] = unicode(e)
            else:
                context['rows'] = rows
                context['workshop'] = data['workshop']
                grades = [r['paper'] for r in rows]
                context['grade_counts'] = [
                    (g, grades.count(g))
                    for g in ('A+', 'A', 'B+', 'B', 'C', 'F') if g in grades]
                if data['preview']:
                    context['preview'] = True
                else:
                    created, updated = _save_python_ws_rows(
                        _python_ws_model(data['workshop']), rows)
                    messages.success(request,
                        '{0} participants added, {1} updated in the {2} '
                        'workshop table.'.format(created, updated,
                                                 data['workshop']))
                    # keep the result for the CSV download link
                    request.session['python_ws_last_upload'] = rows

    elif request.method == 'POST' and 'coord-submit' in request.POST:
        coord_form = PythonWorkshopCoordinatorForm(request.POST,
                                                   prefix='coord')
        if coord_form.is_valid():
            data = coord_form.cleaned_data
            row = python_ws_upload.coordinator_row(
                data['name'], data['email'], data['workshop'],
                data['college'].strip(), _python_ws_date(data['ws_date']))
            created, _ = _save_python_ws_rows(
                _python_ws_model(data['workshop']), [row])
            messages.success(request, 'Coordinator {0} {1}.'.format(
                row['email'], 'added' if created else 'updated'))
            return redirect('certificate:python_workshop_upload')

    context['upload_form'] = upload_form
    context['coord_form'] = coord_form
    context['has_last_upload'] = 'python_ws_last_upload' in request.session
    return render(request, 'python_workshop_upload.html', context)


@staff_member_required
def python_workshop_upload_result(request):
    """Download the last saved upload, same layout as the old scripts."""
    rows = request.session.get('python_ws_last_upload')
    if not rows:
        return redirect('certificate:python_workshop_upload')
    return _python_ws_csv_response(
        rows, python_ws_upload.output_filename(rows[0]['college']))
