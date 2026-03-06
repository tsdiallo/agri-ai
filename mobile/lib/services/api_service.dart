import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/weather_model.dart';

class ApiService {
  // iOS Simulator   → 127.0.0.1:8000  ← utilisé par défaut
  // Android Emulator → 10.0.2.2:8000  (changer si besoin)
  // Appareil physique → IP LAN du Mac (ex: 192.168.1.x:8000)
  static String _baseUrl = 'http://127.0.0.1:8000';

  static void setBaseUrl(String url) {
    _baseUrl = url;
  }

  static String get baseUrl => _baseUrl;

  // Vérifie que le serveur est en ligne
  Future<bool> healthCheck() async {
    try {
      final response = await http
          .get(Uri.parse('$_baseUrl/health'))
          .timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  // Récupère la météo pour une ville
  Future<WeatherModel> getWeather(String city) async {
    final response = await http
        .get(Uri.parse('$_baseUrl/weather/$city'))
        .timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      final data = jsonDecode(utf8.decode(response.bodyBytes));
      // Ajouter les coordonnées depuis la config locale
      data['lat'] = _cityCoords[city.toLowerCase()]?['lat'] ?? 0.0;
      data['lon'] = _cityCoords[city.toLowerCase()]?['lon'] ?? 0.0;
      return WeatherModel.fromJson(data);
    } else {
      throw Exception('Météo indisponible pour $city (${response.statusCode})');
    }
  }

  // Météo par coordonnées GPS
  Future<Map<String, dynamic>> getWeatherByCoords(double lat, double lon) async {
    final uri = Uri.parse('https://api.open-meteo.com/v1/forecast').replace(
      queryParameters: {
        'latitude': lat.toString(),
        'longitude': lon.toString(),
        'current': 'temperature_2m,relative_humidity_2m,precipitation,weather_code,cloud_cover',
        'timezone': 'Africa/Dakar',
      },
    );
    final response = await http.get(uri).timeout(const Duration(seconds: 10));
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    }
    throw Exception('Erreur météo GPS');
  }

  // Envoi message au chatbot
  Future<Map<String, dynamic>> chat({
    required String message,
    required double lat,
    required double lon,
    String language = 'fr',
  }) async {
    final response = await http
        .post(
          Uri.parse('$_baseUrl/chat'),
          headers: {'Content-Type': 'application/json; charset=utf-8'},
          body: jsonEncode({
            'message': message,
            'latitude': lat,
            'longitude': lon,
            'language': language,
          }),
        )
        .timeout(const Duration(seconds: 30));

    if (response.statusCode == 200) {
      return jsonDecode(utf8.decode(response.bodyBytes));
    } else {
      throw Exception('Erreur chatbot: ${response.statusCode}');
    }
  }

  // Recommandations de cultures
  Future<Map<String, dynamic>> getRecommendations(String city) async {
    final response = await http
        .get(Uri.parse('$_baseUrl/recommend/$city'))
        .timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      return jsonDecode(utf8.decode(response.bodyBytes));
    } else {
      throw Exception('Erreur recommandations: ${response.statusCode}');
    }
  }

  // Coordonnées des villes supportées
  static const Map<String, Map<String, double>> _cityCoords = {
    'dakar': {'lat': 14.6925, 'lon': -17.4467},
    'bamako': {'lat': 12.6392, 'lon': -8.0029},
    'abidjan': {'lat': 5.3600, 'lon': -4.0083},
    'ouagadougou': {'lat': 12.3714, 'lon': -1.5197},
    'niamey': {'lat': 13.5127, 'lon': 2.1126},
    'thies': {'lat': 14.7954, 'lon': -16.9281},
    'saint-louis': {'lat': 16.0179, 'lon': -16.4896},
  };

  static const List<Map<String, dynamic>> cities = [
    {'name': 'Dakar', 'lat': 14.6925, 'lon': -17.4467, 'country': 'Sénégal'},
    {'name': 'Bamako', 'lat': 12.6392, 'lon': -8.0029, 'country': 'Mali'},
    {'name': 'Abidjan', 'lat': 5.3600, 'lon': -4.0083, 'country': "Côte d'Ivoire"},
    {'name': 'Ouagadougou', 'lat': 12.3714, 'lon': -1.5197, 'country': 'Burkina Faso'},
    {'name': 'Niamey', 'lat': 13.5127, 'lon': 2.1126, 'country': 'Niger'},
    {'name': 'Thiès', 'lat': 14.7954, 'lon': -16.9281, 'country': 'Sénégal'},
    {'name': 'Saint-Louis', 'lat': 16.0179, 'lon': -16.4896, 'country': 'Sénégal'},
  ];
}
