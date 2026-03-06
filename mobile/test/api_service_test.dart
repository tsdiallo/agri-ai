import 'package:flutter_test/flutter_test.dart';
import 'package:agri_ai/services/api_service.dart';
import 'package:agri_ai/models/weather_model.dart';

void main() {
  group('ApiService - Villes supportées', () {
    test('7 villes disponibles', () {
      expect(ApiService.cities.length, 7);
    });

    test('Dakar dans la liste', () {
      final names = ApiService.cities.map((c) => c['name']).toList();
      expect(names, contains('Dakar'));
    });

    test('Toutes les villes ont lat/lon valides', () {
      for (final city in ApiService.cities) {
        final lat = city['lat'] as double;
        final lon = city['lon'] as double;
        expect(lat, greaterThan(-90));
        expect(lat, lessThan(90));
        expect(lon, greaterThan(-180));
        expect(lon, lessThan(180));
      }
    });

    test('setBaseUrl modifie l\'URL', () {
      const originalUrl = 'http://127.0.0.1:8000';
      ApiService.setBaseUrl('http://192.168.1.100:8000');
      expect(ApiService.baseUrl, 'http://192.168.1.100:8000');
      // Reset vers la valeur par défaut iOS Simulator
      ApiService.setBaseUrl(originalUrl);
      expect(ApiService.baseUrl, originalUrl);
    });
  });

  group('WeatherModel - Types météo', () {
    WeatherModel makeModel(int code) => WeatherModel.fromJson({
          'city': 'Test',
          'temperature': 25.0,
          'humidity': 60.0,
          'precipitation': 0.0,
          'cloud_cover': 0.0,
          'weather_code': code,
          'lat': 0.0,
          'lon': 0.0,
        });

    test('Code 0 = Soleil', () {
      expect(makeModel(0).weatherType, WeatherType.sunny);
    });

    test('Code 2 = Nuageux', () {
      expect(makeModel(2).weatherType, WeatherType.cloudy);
    });

    test('Code 61 = Pluie', () {
      expect(makeModel(61).weatherType, WeatherType.rainy);
    });

    test('Code 95 = Orage', () {
      expect(makeModel(95).weatherType, WeatherType.stormy);
    });
  });
}
