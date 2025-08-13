from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

from chatbot.models import Drug, Interaction
from openai import OpenAI
from django.conf import settings
from .models import Drug
import re
import openai


# NLP
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

def register_view(request):
    error_message = None
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if not (username and email and password):
            error_message = "All fields are required."
        else:
            try:
                validate_email(email)
            except ValidationError:
                error_message = "Invalid email format. Please use xxx@xxx."
            
            if User.objects.filter(username=username).exists():
                error_message = "Username already exists."
            
            if not error_message:
                User.objects.create_user(username=username, email=email, password=password)
                return redirect('login')

    return render(request, 'chatbot/register.html', {'error_message': error_message})

def login_view(request):
    error_message = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user_exists = User.objects.filter(username=username).exists()
        
        if user_exists:
            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)
                return redirect('home')
            else:
                error_message = "The password is incorrect. Please try again."
        else:
            error_message = "The username is incorrect. The user does not exist."
    
    return render(request, 'chatbot/login.html', {'error_message': error_message})

def home_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return render(request, 'chatbot/home.html')


def drug_risk_verification_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    drug1 = drug2 = interaction = error = None
    drug1_input = drug2_input = ""
    checked = False

    if request.method == "POST":
        drug1_input = request.POST.get("drug1", "").strip()
        drug2_input = request.POST.get("drug2", "").strip()
        checked = True

        try:
            drug1 = Drug.objects.get(name__iexact=drug1_input)
            drug2 = Drug.objects.get(name__iexact=drug2_input)
        except Drug.DoesNotExist:
            error = "One or both of the drugs are not found in the database."

        if not error:
            interaction = Interaction.objects.filter(
                drug1=drug1, drug2=drug2
            ).first() or Interaction.objects.filter(
                drug1=drug2, drug2=drug1
            ).first()

    return render(request, "chatbot/drug_risk_verification.html", {
        "drug1": drug1,
        "drug2": drug2,
        "interaction": interaction,
        "error": error,
        "checked": checked,
        "drug1_input": drug1_input,
        "drug2_input": drug2_input
    })


def chatbot_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return render(request, 'chatbot/chatbot.html')



client = OpenAI(api_key=settings.OPENAI_API_KEY)
@csrf_exempt
def chatbot_api_view(request):
    if request.method == 'POST':
        question = request.POST.get('question', '').strip()
        if not question:
            return JsonResponse({'error': 'No question provided'}, status=400)

        print("The question is:", question)

        # Try match with database
        matched_name = extract_drug_name_from_question(question)
        if matched_name:
            drug = Drug.objects.filter(name__iexact=matched_name).first()
            if drug:
                #  Build key fields
                parts = []
                if drug.description:
                    parts.append(f"Description: {drug.description}")
                if drug.indication:
                    parts.append(f"Indication: {drug.indication}")
                if drug.toxicity:
                    parts.append(f"Toxicity: {drug.toxicity}")

                structured_info = "\n\n".join(parts)[:1800]

                if structured_info:
                    try:
                        # Ask GPT to simplify
                        response = client.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[
                                {
                                    "role": "system",
                                    "content": "You are a helpful assistant that explains drug information to patients in simple language."
                                },
                                {
                                    "role": "user",
                                    "content": f"Please explain the following drug information in plain English:\n\n{structured_info}"
                                }
                            ],
                            temperature=0.5,
                            max_tokens=500
                        )
                        answer = response.choices[0].message.content
                        return JsonResponse({'answer': answer})
                    except Exception as e:
                        print("GPT simplification failed:", e)
                        return JsonResponse({
                            'answer': structured_info + "\n\n(Note: GPT simplification failed, showing raw content.)"
                        })

        # Fall back to pure GPT response
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant specialized in explaining medications to patients in an easy-to-understand way."
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                temperature=0.5,
                max_tokens=500
            )
            answer = response.choices[0].message.content
            return JsonResponse({'answer': answer})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)

    return JsonResponse({'error': 'Only POST method is allowed'}, status=405)



client = OpenAI(api_key=settings.OPENAI_API_KEY)
def drug_information_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    result = None
    not_found = False
    gpt_summary = None
    query = ""

    if request.method == 'POST':
        query = request.POST.get('drug_name', '').strip()
        try:
            result = Drug.objects.get(name__iexact=query)

            # construct GPT question
            gpt_question = f"Please briefly describe the drug {result.name} for patients. Include its purpose, dosage, and common side effects. Be patient-friendly. And just tell me the information about the drug directly. Don't say anything unnecessary, such as sure."

            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a helpful assistant specialized in explaining medications to patients in an easy-to-understand way."
                        },
                        {
                            "role": "user",
                            "content": gpt_question
                        }
                    ],
                    temperature=0.5,
                    max_tokens=400
                )
                gpt_summary = response.choices[0].message.content
            except Exception as e:
                gpt_summary = "⚠️ Failed to retrieve explanation from GPT."

        except Drug.DoesNotExist:
            not_found = True

    return render(request, 'chatbot/drug_information.html', {
        'drug': result,
        'not_found': not_found,
        'gpt_summary': gpt_summary,
        'query': query
    })



openai.api_key = settings.OPENAI_API_KEY
def extract_drug_name_from_question(question):
    all_drug_names = Drug.objects.values_list('name', flat=True)
    question_lower = question.lower()

    for name in all_drug_names:
        if name.lower() in question_lower:
            return name
    return None

def build_structured_response(drug):
    parts = []
    if drug.description:
        parts.append(f"Description: {drug.description}")
    if drug.indication:
        parts.append(f"Indication: {drug.indication}")
    if drug.toxicity:
        parts.append(f"Toxicity: {drug.toxicity}")
    if drug.warnings:
        parts.append(f"Warnings: {drug.warnings}")
    if drug.mechanism:
        parts.append(f"Mechanism: {drug.mechanism}")
    if drug.classification:
        parts.append(f"Classification: {drug.classification}")
    return "\n\n".join(parts) if parts else None