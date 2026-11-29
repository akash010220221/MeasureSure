from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.functions import Lower


class Instrument(models.Model):
    """
    A weighing or measuring instrument owned by an applicant.
    One physical instrument (serial number) has one record and can go
    through many verification requests over its life (periodic re-verification).
    """

    class Category(models.TextChoices):
        WEIGHING       = "weighing",       "Weighing Instrument"
        WEIGHT         = "weight",         "Weight (Standard Mass)"
        LENGTH         = "length",         "Length Measure"
        VOLUME         = "volume",         "Volumetric Measure"
        FUEL_DISPENSER = "fuel_dispenser", "Fuel Dispenser"
        OTHER          = "other",          "Other"

    class AccuracyClass(models.TextChoices):
        # Accuracy classes for non-automatic weighing instruments (OIML R 76)
        SPECIAL  = "I",    "Class I (Special)"
        HIGH     = "II",   "Class II (High)"
        MEDIUM   = "III",  "Class III (Medium)"
        ORDINARY = "IIII", "Class IIII (Ordinary)"

    class Unit(models.TextChoices):
        MG = "mg", "mg"
        G  = "g",  "g"
        KG = "kg", "kg"
        T  = "t",  "tonne"
        ML = "mL", "mL"
        L  = "L",  "L"
        MM = "mm", "mm"
        CM = "cm", "cm"
        M  = "m",  "m"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="instruments",
    )

    # Identity
    name          = models.CharField(max_length=200, help_text="e.g. Electronic Weighing Scale")
    category      = models.CharField(max_length=20, choices=Category.choices, default=Category.WEIGHING)
    manufacturer  = models.CharField(max_length=200, blank=True)
    model_number  = models.CharField(max_length=100, blank=True)
    serial_number = models.CharField(max_length=100)

    # Metrological characteristics (optional — depend on the category)
    accuracy_class = models.CharField(max_length=4, choices=AccuracyClass.choices, blank=True)
    max_capacity   = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True,
        validators=[MinValueValidator(0)], help_text="Max",
    )
    min_capacity   = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True,
        validators=[MinValueValidator(0)], help_text="Min",
    )
    scale_interval = models.DecimalField(
        max_digits=12, decimal_places=6, null=True, blank=True,
        validators=[MinValueValidator(0)], help_text="Verification scale interval (e)",
    )
    unit = models.CharField(max_length=4, choices=Unit.choices, blank=True)

    location = models.CharField(max_length=255, blank=True, help_text="Place where the instrument is used")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Serial numbers are unique regardless of letter case
            models.UniqueConstraint(Lower("serial_number"), name="instrument_serial_unique_ci"),
        ]

    def __str__(self):
        return f"{self.name} ({self.serial_number})"

    def clean(self):
        errors = {}
        if self.min_capacity is not None and self.max_capacity is not None \
                and self.min_capacity >= self.max_capacity:
            errors["min_capacity"] = "Min capacity must be less than Max capacity."
        if self.scale_interval is not None and self.max_capacity is not None \
                and self.scale_interval >= self.max_capacity:
            errors["scale_interval"] = "Scale interval (e) must be less than Max capacity."
        has_measure = any(v is not None for v in (self.max_capacity, self.min_capacity, self.scale_interval))
        if has_measure and not self.unit:
            errors["unit"] = "Select a unit for the capacity values."
        if errors:
            raise ValidationError(errors)
