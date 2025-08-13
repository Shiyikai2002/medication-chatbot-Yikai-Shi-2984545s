from django.db import models

# drug information model
class Drug(models.Model):
    drugbank_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    indication = models.TextField(null=True, blank=True)
    toxicity = models.TextField(null=True, blank=True)      
    warnings = models.TextField(null=True, blank=True)      
    mechanism = models.TextField(null=True, blank=True)     
    classification = models.CharField(max_length=200, null=True, blank=True)

    def __str__(self):
        return self.name

# drug interaction model
class Interaction(models.Model):
    drug1 = models.ForeignKey(Drug, on_delete=models.CASCADE, related_name="interactions_as_primary")
    drug2 = models.ForeignKey(Drug, on_delete=models.CASCADE, related_name="interactions_as_secondary")
    description = models.TextField(null=True, blank=True)   

    def __str__(self):
        return f"{self.drug1.name} ↔ {self.drug2.name}"
