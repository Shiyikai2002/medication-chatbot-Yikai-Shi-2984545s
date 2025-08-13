import os
import django
import xml.etree.ElementTree as ET

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ai_chatbot.settings")
django.setup()

from chatbot.models import Drug

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
XML_FILE = os.path.join(BASE_DIR, "..", "full database.xml")  

NS = "{http://www.drugbank.ca}"

tree = ET.parse(XML_FILE)
root = tree.getroot()

success_count = 0
skip_count = 0

for drug in root.findall(f".//{NS}drug"):
    drugbank_id = drug.find(f"{NS}drugbank-id")
    name = drug.find(f"{NS}name")
    description = drug.find(f"{NS}description")
    indication = drug.find(f"{NS}indication")
    toxicity = drug.find(f"{NS}toxicity")
    warnings = drug.find(f"{NS}warnings")
    mechanism = drug.find(f"{NS}mechanism-of-action")
    classification = drug.find(f"{NS}classification/{NS}class")

    if not (drugbank_id is not None and name is not None):
        continue

    if Drug.objects.filter(drugbank_id=drugbank_id.text).exists():
        skip_count += 1
        continue

    Drug.objects.create(
        drugbank_id=drugbank_id.text,
        name=name.text,
        description=description.text if description is not None else "",
        indication=indication.text if indication is not None else "",
        toxicity=toxicity.text if toxicity is not None else "",
        warnings=warnings.text if warnings is not None else "",
        mechanism=mechanism.text if mechanism is not None else "",
        classification=classification.text if classification is not None else ""
    )
    success_count += 1

print(f"✅ create {success_count} drugs record，skip {skip_count} times.")
