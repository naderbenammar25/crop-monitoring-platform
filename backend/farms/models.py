from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from users.models import User

class FarmProfile(models.Model):
    CROP_TYPES = [
        ('wheat', 'Blé'),
        ('corn', 'Maïs'),
        ('vegetables', 'Légumes'),
        ('fruits', 'Fruits'),
        ('other', 'Autre'),
    ]
    
    name = models.CharField(max_length=200, verbose_name="Nom de la ferme")
    owner = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='farms',
        verbose_name="Propriétaire"
    )
    location = models.CharField(max_length=200, verbose_name="Localisation")
    size_hectares = models.FloatField(
        validators=[MinValueValidator(0.1)],
        verbose_name="Superficie (hectares)"
    )
    crop_type = models.CharField(
        max_length=20, 
        choices=CROP_TYPES,
        verbose_name="Type de culture"
    )
    description = models.TextField(blank=True, verbose_name="Description")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'farm_profile'
        verbose_name = "Profil de Ferme"
        verbose_name_plural = "Profils de Fermes"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.get_crop_type_display()}"

class FieldPlot(models.Model):
    farm = models.ForeignKey(
        FarmProfile, 
        on_delete=models.CASCADE, 
        related_name='plots',
        verbose_name="Ferme"
    )
    plot_name = models.CharField(max_length=100, verbose_name="Nom de la parcelle")
    crop_variety = models.CharField(max_length=100, verbose_name="Variété de culture")
    size_hectares = models.FloatField(
        validators=[MinValueValidator(0.01)],
        verbose_name="Superficie (hectares)"
    )
    location_coordinates = models.CharField(
        max_length=100, 
        blank=True,
        verbose_name="Coordonnées GPS"
    )
    soil_type = models.CharField(
        max_length=50, 
        blank=True,
        verbose_name="Type de sol"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'field_plot'
        verbose_name = "Parcelle"
        verbose_name_plural = "Parcelles"
        ordering = ['plot_name']
    
    def __str__(self):
        return f"{self.plot_name} - {self.farm.name}"

class SensorReading(models.Model):
    SENSOR_TYPES = [
        ('moisture', 'Humidité du Sol'),
        ('temperature', 'Température Air'),
        ('humidity', 'Humidité Air'),
    ]
    
    plot = models.ForeignKey(
        FieldPlot, 
        on_delete=models.CASCADE, 
        related_name='sensor_readings',
        verbose_name="Parcelle"
    )
    sensor_type = models.CharField(
        max_length=20, 
        choices=SENSOR_TYPES,
        verbose_name="Type de Capteur"
    )
    value = models.FloatField(verbose_name="Valeur")
    unit = models.CharField(max_length=10, default="", verbose_name="Unité")
    timestamp = models.DateTimeField(auto_now_add=True)
    source = models.CharField(
        max_length=50, 
        default='simulator',
        verbose_name="Source"
    )
    
    class Meta:
        db_table = 'sensor_reading'
        verbose_name = "Lecture Capteur"
        verbose_name_plural = "Lectures Capteurs"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['plot', 'sensor_type', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.plot.plot_name} - {self.get_sensor_type_display()}: {self.value}{self.unit}"
    
    def save(self, *args, **kwargs):
        # Définir l'unité automatiquement selon le type de capteur
        if self.sensor_type == 'moisture':
            self.unit = '%'
        elif self.sensor_type == 'temperature':
            self.unit = '°C'
        elif self.sensor_type == 'humidity':
            self.unit = '%'
        super().save(*args, **kwargs)

class AnomalyEvent(models.Model):
    ANOMALY_TYPES = [
        ('moisture_drop', 'Chute d\'Humidité'),
        ('temperature_spike', 'Pic de Température'),
        ('humidity_anomaly', 'Anomalie d\'Humidité'),
        ('sensor_failure', 'Défaillance Capteur'),
        ('irrigation_issue', 'Problème d\'Irrigation'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', 'Faible'),
        ('medium', 'Moyenne'),
        ('high', 'Élevée'),
        ('critical', 'Critique'),
    ]
    
    plot = models.ForeignKey(
        FieldPlot, 
        on_delete=models.CASCADE, 
        related_name='anomalies',
        verbose_name="Parcelle"
    )
    anomaly_type = models.CharField(
        max_length=20, 
        choices=ANOMALY_TYPES,
        verbose_name="Type d'Anomalie"
    )
    severity = models.CharField(
        max_length=10, 
        choices=SEVERITY_LEVELS,
        verbose_name="Sévérité"
    )
    detected_at = models.DateTimeField(auto_now_add=True)
    model_confidence = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        verbose_name="Confiance du Modèle"
    )
    description = models.TextField(blank=True, verbose_name="Description")
    is_resolved = models.BooleanField(default=False, verbose_name="Résolu")
    
    class Meta:
        db_table = 'anomaly_event'
        verbose_name = "Événement Anomalie"
        verbose_name_plural = "Événements d'Anomalies"
        ordering = ['-detected_at']
    
    def __str__(self):
        return f"{self.get_anomaly_type_display()} - {self.get_severity_display()} - {self.plot.plot_name}"

class AgentRecommendation(models.Model):
    CONFIDENCE_LEVELS = [
        ('low', 'Faible'),
        ('medium', 'Moyenne'),
        ('high', 'Élevée'),
    ]
    
    anomaly_event = models.OneToOneField(
        AnomalyEvent, 
        on_delete=models.CASCADE, 
        related_name='recommendation',
        verbose_name="Événement Anomalie"
    )
    recommended_action = models.CharField(
        max_length=200,
        verbose_name="Action Recommandée"
    )
    explanation_text = models.TextField(verbose_name="Explication")
    confidence = models.CharField(
        max_length=10, 
        choices=CONFIDENCE_LEVELS,
        verbose_name="Niveau de Confiance"
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    implemented = models.BooleanField(default=False, verbose_name="Mis en Œuvre")
    
    class Meta:
        db_table = 'agent_recommendation'
        verbose_name = "Recommandation Agent"
        verbose_name_plural = "Recommandations Agent"
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"Recommandation pour {self.anomaly_event.anomaly_type}"