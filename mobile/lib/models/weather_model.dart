class WeatherModel {
  final String city;
  final double temperature;
  final double humidity;
  final double precipitation;
  final double cloudCover;
  final int weatherCode;
  final double lat;
  final double lon;

  const WeatherModel({
    required this.city,
    required this.temperature,
    required this.humidity,
    required this.precipitation,
    required this.cloudCover,
    required this.weatherCode,
    required this.lat,
    required this.lon,
  });

  factory WeatherModel.fromJson(Map<String, dynamic> json) {
    return WeatherModel(
      city: json['city'] ?? '',
      temperature: (json['temperature'] ?? 0).toDouble(),
      humidity: (json['humidity'] ?? 0).toDouble(),
      precipitation: (json['precipitation'] ?? 0).toDouble(),
      cloudCover: (json['cloud_cover'] ?? 0).toDouble(),
      weatherCode: json['weather_code'] ?? 0,
      lat: (json['lat'] ?? 0).toDouble(),
      lon: (json['lon'] ?? 0).toDouble(),
    );
  }

  String get weatherDescription {
    if (weatherCode == 0) return 'Ciel dégagé';
    if (weatherCode <= 2) return 'Principalement dégagé';
    if (weatherCode <= 3) return 'Partiellement nuageux';
    if (weatherCode <= 48) return 'Brouillard';
    if (weatherCode <= 55) return 'Bruine';
    if (weatherCode <= 65) return 'Pluie';
    if (weatherCode <= 75) return 'Neige';
    if (weatherCode <= 82) return 'Averses';
    if (weatherCode <= 99) return 'Orage';
    return 'Inconnu';
  }

  String get weatherEmoji {
    if (weatherCode == 0) return '☀️';
    if (weatherCode <= 2) return '🌤️';
    if (weatherCode <= 3) return '⛅';
    if (weatherCode <= 48) return '🌫️';
    if (weatherCode <= 55) return '🌦️';
    if (weatherCode <= 65) return '🌧️';
    if (weatherCode <= 75) return '🌨️';
    if (weatherCode <= 82) return '🌦️';
    return '⛈️';
  }

  WeatherType get weatherType {
    if (weatherCode == 0) return WeatherType.sunny;
    if (weatherCode <= 3) return WeatherType.cloudy;
    if (weatherCode <= 65) return WeatherType.rainy;
    if (weatherCode >= 95) return WeatherType.stormy;
    return WeatherType.cloudy;
  }
}

enum WeatherType { sunny, cloudy, rainy, stormy }

class RecommendationModel {
  final String culture;
  final String reason;
  final String advice;

  const RecommendationModel({
    required this.culture,
    required this.reason,
    required this.advice,
  });

  factory RecommendationModel.fromJson(Map<String, dynamic> json) {
    return RecommendationModel(
      culture: json['culture'] ?? '',
      reason: json['reason'] ?? '',
      advice: json['advice'] ?? '',
    );
  }
}
