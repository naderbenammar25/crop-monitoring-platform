from rest_framework import serializers
from .models import FarmProfile, FieldPlot, SensorReading, AnomalyEvent, AgentRecommendation
from users.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'first_name', 'last_name', 'phone']
        read_only_fields = ['id']

class FarmProfileSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    plots_count = serializers.SerializerMethodField()
    
    class Meta:
        model = FarmProfile
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_plots_count(self, obj):
        return obj.plots.count()

class FieldPlotSerializer(serializers.ModelSerializer):
    farm_name = serializers.CharField(source='farm.name', read_only=True)
    latest_sensor_data = serializers.SerializerMethodField()
    
    class Meta:
        model = FieldPlot
        fields = '__all__'
        read_only_fields = ['id', 'created_at']
    
    def get_latest_sensor_data(self, obj):
        latest_readings = obj.sensor_readings.order_by('-timestamp')[:3]
        return SensorReadingSerializer(latest_readings, many=True).data

class SensorReadingSerializer(serializers.ModelSerializer):
    plot_name = serializers.CharField(source='plot.plot_name', read_only=True)
    farm_name = serializers.CharField(source='plot.farm.name', read_only=True)
    
    class Meta:
        model = SensorReading
        fields = '__all__'
        read_only_fields = ['id', 'timestamp']
    
    def validate_value(self, value):
        sensor_type = self.initial_data.get('sensor_type')
        
        if sensor_type == 'moisture' and (value < 0 or value > 100):
            raise serializers.ValidationError("L'humidité du sol doit être entre 0% et 100%")
        elif sensor_type == 'temperature' and (value < -50 or value > 60):
            raise serializers.ValidationError("La température doit être entre -50°C et 60°C")
        elif sensor_type == 'humidity' and (value < 0 or value > 100):
            raise serializers.ValidationError("L'humidité air doit être entre 0% et 100%")
        
        return value

class AnomalyEventSerializer(serializers.ModelSerializer):
    plot_name = serializers.CharField(source='plot.plot_name', read_only=True)
    farm_name = serializers.CharField(source='plot.farm.name', read_only=True)
    
    class Meta:
        model = AnomalyEvent
        fields = '__all__'
        read_only_fields = ['id', 'detected_at']

class AgentRecommendationSerializer(serializers.ModelSerializer):
    anomaly_details = AnomalyEventSerializer(source='anomaly_event', read_only=True)
    
    class Meta:
        model = AgentRecommendation
        fields = '__all__'
        read_only_fields = ['id', 'generated_at']