from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

class Medicine(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)  # NEW line
    name = models.CharField(max_length=100)  # medicine name
    quantity = models.IntegerField()         # how many are in stock
    expiry_date = models.DateField()         # expiry date

    def __str__(self):
        return self.name

class Sale(models.Model):
    medicine = models.ForeignKey('Medicine', on_delete=models.CASCADE)
    quantity_sold = models.PositiveIntegerField()
    date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"{self.medicine.name} - {self.quantity_sold} on {self.date}"

class Pharmacy(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.name