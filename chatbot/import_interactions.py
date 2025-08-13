import os
import django
import xml.etree.ElementTree as ET

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ai_chatbot.settings")
django.setup()

from chatbot.models import Drug, Interaction

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
XML_FILE = os.path.join(BASE_DIR, "..", "full database.xml")

NS = "{http://www.drugbank.ca}"
tree = ET.parse(XML_FILE)
root = tree.getroot()

count = 0
skip = 0

for drug in root.findall(f".//{NS}drug"):
    drugbank_id_elem = drug.find(f"{NS}drugbank-id")
    if drugbank_id_elem is None:
        continue

    try:
        primary_drug = Drug.objects.get(drugbank_id=drugbank_id_elem.text)
    except Drug.DoesNotExist:
        continue

    interactions = drug.find(f"{NS}drug-interactions")
    if interactions is None:
        continue

    for item in interactions.findall(f"{NS}drug-interaction"):
        target_id = item.find(f"{NS}drugbank-id")
        description = item.find(f"{NS}description")

        if target_id is None or description is None:
            continue

        try:
            secondary_drug = Drug.objects.get(drugbank_id=target_id.text)
        except Drug.DoesNotExist:
            skip += 1
            continue

        if Interaction.objects.filter(drug1=primary_drug, drug2=secondary_drug).exists():
            continue

        Interaction.objects.create(
            drug1=primary_drug,
            drug2=secondary_drug,
            description=description.text
        )
        count += 1

print(f"✅ create {count} interaction record，skip {skip} times.")
